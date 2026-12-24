import io
import json
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings
from requests import HTTPError, Response
from requests.exceptions import ConnectionError

COMMAND_VALIDATE = "pgx_search_app.management.commands.validate_variants.validate_variants"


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


def run_command(*args):
    output = io.StringIO()
    call_command("validate_variants", *args, stdout=output)
    return output.getvalue()


@patch(COMMAND_VALIDATE, return_value=[{"result": "ok"}])
def test_accepts_json_input_file(validate, tmp_path):
    path = tmp_path / "variants.json"
    path.write_text(
        '[{"description": "NC_000017.10:g.48275363C>A", "genome_build": "GRCh38"}]',
        encoding="utf-8",
    )

    output = run_command(f"--input={path}")

    assert json.loads(output) == [{"result": "ok"}]
    assert validate.call_args.args[0] == [
        {"description": "NC_000017.10:g.48275363C>A", "genome_build": "GRCh38"}
    ]


def test_rejects_input_combined_with_direct_options(tmp_path):
    with pytest.raises(CommandError, match="either --input"):
        run_command(f"--input={tmp_path / 'x.json'}", "--variant=NM_000088.3:c.589G>T")


def test_reports_missing_input_file(tmp_path):
    with pytest.raises(CommandError, match="Could not read variant JSON"):
        run_command(f"--input={tmp_path / 'missing.json'}")


def test_reports_invalid_json(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(CommandError, match="Could not read variant JSON"):
        run_command(f"--input={path}")


def test_rejects_json_that_is_not_a_list(tmp_path):
    path = tmp_path / "object.json"
    path.write_text('{"description": "x"}', encoding="utf-8")

    with pytest.raises(CommandError, match="must be a list"):
        run_command(f"--input={path}")


@patch(
    COMMAND_VALIDATE,
    side_effect=ValueError("Each variant must have a non-empty description."),
)
def test_reports_invalid_variant_as_command_error(_validate):
    with pytest.raises(CommandError, match="non-empty description"):
        run_command("--variant= ", "--genome-build=GRCh38")


def test_reports_http_status_in_request_error():
    response = Response()
    response.status_code = 503
    error = HTTPError("503 Server Error: Bearer abc.def.ghi", response=response)

    with patch(COMMAND_VALIDATE, side_effect=error):
        with pytest.raises(CommandError) as raised:
            run_command("--variant=NM_000088.3:c.589G>T", "--genome-build=GRCh38")

    message = str(raised.value)
    assert "HTTPError, HTTP 503" in message
    assert "abc.def.ghi" not in message
    assert "Bearer [redacted]" in message
