from unittest.mock import patch

from django.core.cache import cache

from pgx_search_app.services import variant_validator as validator
from pharmstarx import settings as project_settings


def diskcache_settings(location):
    return {
        "default": {
            "BACKEND": "diskcache.DjangoCache",
            "LOCATION": str(location),
            "TIMEOUT": None,
        }
    }


def test_project_uses_persistent_diskcache():
    assert project_settings.CACHES["default"]["BACKEND"] == "diskcache.DjangoCache"
    assert project_settings.CACHES["default"]["TIMEOUT"] is None


@patch.object(validator, "_get_auth_state", return_value={"id_token": "id"})
@patch.object(validator, "call_algorithm_api")
def test_result_cached_by_one_process_is_reused_by_the_next(
    call_api, _auth, settings, tmp_path
):
    call_api.return_value = {
        "flag": "gene_variant",
        "NM_000088.4:c.589G>T": {"submitted_variant": "NC_000017.10:g.48275363C>A"},
    }
    variant = {"description": "NC_000017.10:g.48275363C>A", "genome_build": "GRCh38"}

    settings.CACHES = diskcache_settings(tmp_path)
    first = validator.validate_variants([variant])

    # Reassigning CACHES drops Django's cache connections, just as a new
    # manage.py process would start with none; so the data must come from disk.
    settings.CACHES = diskcache_settings(tmp_path)
    second = validator.validate_variants([variant])

    assert second == first
    assert call_api.call_count == 1


def test_add_is_atomic_for_the_auth_lock(settings, tmp_path):
    settings.CACHES = diskcache_settings(tmp_path)

    assert cache.add(validator.AUTH_LOCK_KEY, "first", timeout=30) is True
    assert cache.add(validator.AUTH_LOCK_KEY, "second", timeout=30) is False
    assert cache.get(validator.AUTH_LOCK_KEY) == "first"
