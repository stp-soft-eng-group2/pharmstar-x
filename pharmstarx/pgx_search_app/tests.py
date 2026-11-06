import io
import json
import time
from unittest.mock import patch

from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, SimpleTestCase, override_settings
from pgx_search_app.services import variant_validator as validator
from requests.exceptions import ConnectionError


class VariantValidatorServiceTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    @override_settings(
        VARIANT_VALIDATOR_CACHE_TTL=86400, VARIANT_VALIDATOR_MISSING_CACHE_TTL=60
    )
    @patch.object(
        validator,
        "_get_auth_state",
        return_value={"id_token": "id", "session_cookie": "cookie"},
    )
    @patch.object(validator, "call_algorithm_api")
    def test_caches_each_result_independently_and_forces_mane_select(
        self, call_api, _auth
    ):
        call_api.side_effect = [
            {
                "flag": "gene_variant",
                "NM_000088.4:c.589G>T": {"submitted_variant": "NM_000088.3:c.589G>T"},
            },
            {
                "flag": "gene_variant",
                "NM_000518.6:c.20A>T": {"submitted_variant": "NM_000518.5:c.20A>T"},
            },
        ]
        first = {"description": "NM_000088.3:c.589G>T", "genome_build": "GRCh38"}
        second = {"description": "NM_000518.5:c.20A>T", "genome_build": "GRCh38"}

        first_result = validator.validate_variants([first, second])
        second_result = validator.validate_variants([second, first])

        self.assertEqual(
            first_result[0]["NM_000088.4:c.589G>T"]["submitted_variant"],
            "NM_000088.3:c.589G>T",
        )
        self.assertEqual(
            first_result[1]["NM_000518.6:c.20A>T"]["submitted_variant"],
            "NM_000518.5:c.20A>T",
        )
        self.assertEqual(second_result, [first_result[1], first_result[0]])
        self.assertEqual(call_api.call_count, 2)
        for call in call_api.call_args_list:
            payload = call.args[2]
            self.assertEqual(len(payload), 1)
            self.assertEqual(payload[0]["select_transcripts"], ["mane_select"])

    @override_settings(VARIANT_VALIDATOR_MISSING_CACHE_TTL=60)
    @patch.object(
        validator,
        "_get_auth_state",
        return_value={"id_token": "id", "session_cookie": None},
    )
    @patch.object(
        validator,
        "call_algorithm_api",
        return_value={"flag": "gene_variant", "metadata": {}},
    )
    def test_briefly_caches_missing_result(self, call_api, _auth):
        variant = {"description": "not-found", "genome_build": "GRCh38"}

        validator.validate_variants([variant])
        validator.validate_variants([variant])

        self.assertEqual(call_api.call_count, 1)

    def test_normalizes_alias_and_rejects_multiple_descriptions(self):
        normalized = validator._normalize_variant(
            {"variant_description": ["NM_000088.3:c.589G>T"], "genome_build": "GRCh38"}
        )
        self.assertEqual(normalized["select_transcripts"], ["mane_select"])
        with self.assertRaises(ValueError):
            validator._normalize_variant(
                {"variant_description": ["a", "b"], "genome_build": "GRCh38"}
            )

    @patch.object(validator, "_refresh_auth_state")
    def test_expired_cached_token_is_refreshed(self, refresh):
        stale_state = {
            "id_token": "expired",
            "refresh_token": "refresh",
            "session_cookie": "session-cookie",
            "expires_at": time.time() - 10,
        }
        refreshed_state = {
            **stale_state,
            "id_token": "new-id",
            "expires_at": time.time() + 3600,
        }
        cache.set(validator.AUTH_CACHE_KEY, stale_state)
        refresh.return_value = refreshed_state

        state = validator._get_auth_state()

        self.assertEqual(state["id_token"], "new-id")
        refresh.assert_called_once_with(stale_state)

    @patch.object(
        validator,
        "_get_auth_state",
        side_effect=[
            {"id_token": "old-id", "session_cookie": "session-cookie"},
            {"id_token": "new-id", "session_cookie": "rotated-cookie"},
        ],
    )
    @patch.object(validator, "call_algorithm_api")
    def test_auth_rejection_refreshes_and_retries_once(self, call_api, get_auth):
        unauthorized = validator.requests.HTTPError()
        unauthorized.response = type("Response", (), {"status_code": 401})()
        call_api.side_effect = [unauthorized, {"flag": "gene_variant", "metadata": {}}]

        result = validator.validate_variants(
            [{"description": "NM_000088.3:c.589G>T", "genome_build": "GRCh38"}]
        )

        self.assertEqual(result[0]["flag"], "gene_variant")
        self.assertEqual(call_api.call_count, 2)
        self.assertEqual(call_api.call_args_list[1].args[0], "new-id")
        get_auth.assert_called_with(force_refresh=True)


class ValidateVariantsCommandTests(SimpleTestCase):
    @patch("pgx_search_app.management.commands.validate_variants.validate_variants")
    def test_accepts_repeated_direct_options(self, validate):
        validate.return_value = [{"result": "ok"}]
        output = io.StringIO()

        call_command(
            "validate_variants",
            "--variant=NM_000088.3:c.589G>T",
            "--genome-build=GRCh38",
            stdout=output,
        )

        self.assertEqual(json.loads(output.getvalue()), [{"result": "ok"}])
        self.assertEqual(
            validate.call_args.args[0],
            [{"description": "NM_000088.3:c.589G>T", "genome_build": "GRCh38"}],
        )

    @patch("pgx_search_app.management.commands.validate_variants.validate_variants")
    @patch(
        "pgx_search_app.management.commands.validate_variants.sys.stdin",
        new_callable=io.StringIO,
    )
    def test_accepts_json_from_stdin(self, stdin, validate):
        stdin.write('[{"description":"NM_000088.3:c.589G>T","genome_build":"GRCh38"}]')
        stdin.seek(0)
        validate.return_value = []

        call_command("validate_variants", "--input=-", stdout=io.StringIO())

        self.assertEqual(len(validate.call_args.args[0]), 1)

    def test_requires_matching_direct_options(self):
        with self.assertRaises(CommandError):
            call_command(
                "validate_variants",
                "--variant=NM_000088.3:c.589G>T",
                stdout=io.StringIO(),
            )

    @override_settings(
        VARIANT_VALIDATOR_EMAIL="validator@example.com",
        VARIANT_VALIDATOR_PASSWORD="secret-password",
    )
    @patch(
        "pgx_search_app.management.commands.validate_variants.validate_variants",
        side_effect=ConnectionError(
            "HTTPSConnectionPool(host='shaipup.com'): Name or service not known"
        ),
    )
    def test_reports_sanitized_network_error_details(self, _validate):
        with self.assertRaises(CommandError) as raised:
            call_command(
                "validate_variants",
                "--variant=NM_000088.3:c.589G>T",
                "--genome-build=GRCh38",
                stdout=io.StringIO(),
            )

        message = str(raised.exception)
        self.assertIn("ConnectionError", message)
        self.assertIn("shaipup.com", message)
        self.assertNotIn("secret-password", message)
        self.assertNotIn("validator@example.com", message)


class StarAlleleSearchDemoTests(SimpleTestCase):
    def setUp(self):
        self.client = Client()

    def test_search_page_renders_initial_state(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Find a star allele.")
        self.assertContains(
            response, "All records on this page are static demonstration data."
        )
        self.assertContains(response, 'name="allele"')

    def test_known_allele_returns_paragraph_fields(self):
        response = self.client.post("/", {"allele": "*2"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "CYP2C19")
        self.assertContains(response, "NM_000769.4:c.681G&gt;A")
        self.assertContains(response, "No function")
        self.assertContains(
            response, "Illustrative content only. Not a clinical interpretation."
        )
        self.assertContains(response, 'class="result-lines"')

    def test_accepts_gene_prefix_and_case_insensitively(self):
        response = self.client.post("/", {"allele": "cyp2c19 *17"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Increased function")
        self.assertContains(response, "Example phenotype: ultrarapid metabolizer")

    def test_unknown_allele_shows_not_found(self):
        response = self.client.post("/", {"allele": "*99"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No sample record found")
        self.assertContains(response, "CYP2C19 *99")

    def test_invalid_input_shows_format_hint(self):
        response = self.client.post("/", {"allele": "not an allele"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter an allele such as *2 or CYP2C19 *17.")
