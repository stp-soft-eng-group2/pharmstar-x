import pytest
import requests
from django.core.cache import cache


@pytest.fixture(autouse=True)
def isolated_cache(settings):
    """
    Give every test its own empty in-memory cache.

    This ensures tests never read or write the project's persistent cache.
    """
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "pharmstarx-tests",
        }
    }
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def no_pharmvar_api(settings):
    """Keep the PharmVar API fallback off, even if .env turns it on."""
    settings.PHARMVAR_API_FALLBACK = False


@pytest.fixture(autouse=True)
def no_network_get(monkeypatch):
    """
    Fail any real HTTP GET (PharmVar, ClinPGx guidelines) as if offline.

    Tests that need a response replace requests.get themselves.
    """

    def offline(*args, **kwargs):
        raise requests.ConnectionError("network disabled in tests")

    monkeypatch.setattr(requests, "get", offline)
