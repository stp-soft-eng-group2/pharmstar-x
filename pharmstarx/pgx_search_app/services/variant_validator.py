import base64
import binascii
import hashlib
import json
import logging
import os
import threading
import time

import requests

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pharmstarx.settings")

from django.conf import settings
from django.core.cache import cache
from pgx_search_app.services.variant_summary import (
    genome_build_for,
    summarise_variant,
    variant_entries,
)

# Configuration
EMAIL = settings.VARIANT_VALIDATOR_EMAIL
PASSWORD = settings.VARIANT_VALIDATOR_PASSWORD

VARIANT_VALIDATOR_URL = "https://shaipup.com/market/shaip/variantvalidator?owner=VariantValidator&shaip=rest-variantvalidator2"
TOKEN_URL = "https://shaipup.com/market/token"
REFRESH_URL = "https://shaipup.com/market/refreshtoken"
RETRYABLE_STATUS_CODES = {429, 502, 503, 504}
TOKEN_REFRESH_MARGIN = 60
AUTH_CACHE_KEY = "variant-validator:auth:v1"
AUTH_LOCK_KEY = "variant-validator:auth-lock:v1"
AUTH_LOCK = threading.Lock()

logger = logging.getLogger(__name__)


class VariantValidatorError(Exception):
    """Raised when VariantValidator cannot validate one or more variants."""


def _token_expiry(token):
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        expiry = json.loads(base64.urlsafe_b64decode(payload)).get("exp")
        return float(expiry) if expiry is not None else time.time() + 3600
    except (IndexError, ValueError, TypeError, UnicodeDecodeError, binascii.Error):
        return time.time() + 3600


def _request_timeout():
    """(connect, read) timeout in seconds for every VariantValidator request."""
    return (
        float(getattr(settings, "VARIANT_VALIDATOR_CONNECT_TIMEOUT", 5)),
        float(getattr(settings, "VARIANT_VALIDATOR_READ_TIMEOUT", 45)),
    )


def _post_with_retry(url, **kwargs):
    """POST, retrying transient failures (timeouts, connection errors, 429/5xx).

    The VariantValidator POST only reads data, so repeating it is safe. Other
    HTTP errors, including 401/403, are raised at once so the caller can
    refresh credentials.
    """
    max_retries = max(0, int(getattr(settings, "VARIANT_VALIDATOR_MAX_RETRIES", 1)))
    backoff = max(0.0, float(getattr(settings, "VARIANT_VALIDATOR_RETRY_BACKOFF", 2)))
    
    for attempt in range(max_retries + 1):
        try:
            response = requests.post(url, timeout=_request_timeout(), **kwargs)
            response.raise_for_status()
            return response
        except (requests.Timeout, requests.ConnectionError):
            if attempt == max_retries:
                raise
        except requests.HTTPError as error:
            status = getattr(error.response, "status_code", None)
            if status not in RETRYABLE_STATUS_CODES or attempt == max_retries:
                raise
        time.sleep(backoff * 2**attempt)


def get_initial_tokens(email, password):
    """Gets the initial ID Token, Refresh Token, and Session Cookie."""
    credentials = f"{email}:{password}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    headers = {"Authorization": f"Basic {encoded_credentials}"}

    response = requests.get(TOKEN_URL, headers=headers, timeout=_request_timeout())
    response.raise_for_status()  # Raises an exception for bad responses

    id_token = response.headers.get("Authorization", "").replace("Bearer ", "")
    refresh_token = response.json().get("refreshToken")
    session_cookie = response.cookies.get("session")
    if not id_token or not refresh_token:
        raise VariantValidatorError(
            "VariantValidator authentication response was incomplete."
        )

    return id_token, refresh_token, session_cookie


def refresh_id_token(refresh_token, session_cookie):
    """Uses the Refresh Token to get a new ID Token."""
    headers = {"Authorization": f"Bearer {refresh_token}"}
    cookies = {"session": session_cookie} if session_cookie else None

    response = requests.get(
        REFRESH_URL, headers=headers, cookies=cookies, timeout=_request_timeout()
    )
    response.raise_for_status()

    new_id_token = response.json().get("userIDToken")
    if not new_id_token:
        raise VariantValidatorError(
            "VariantValidator refresh response did not contain an ID token."
        )
    return new_id_token


def call_algorithm_api(id_token, algorithm_url, payload, session_cookie):
    """Calls the target algorithm API with the ID Token."""
    headers = {
        "Authorization": f"Bearer {id_token}",
        "Content-Type": "application/json",
    }
    cookies = {"session": session_cookie} if session_cookie else None

    response = _post_with_retry(
        algorithm_url,
        headers=headers,
        cookies=cookies,
        json=payload,
    )
    return response.json()


def _cache_ttl(name, default):
    return max(0, int(getattr(settings, name, default)))


def _normalize_variant(variant):
    if not isinstance(variant, dict):
        raise ValueError(
            "Each variant must be an object with description and genome_build."
        )
    description = variant.get("description", variant.get("variant_description"))
    if isinstance(description, list):
        if len(description) != 1:
            raise ValueError(
                "Each variant must contain exactly one variant description."
            )
        description = description[0]
    genome_build = variant.get("genome_build")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("Each variant must have a non-empty description.")
    if not isinstance(genome_build, str) or not genome_build.strip():
        raise ValueError("Each variant must have a non-empty genome_build.")
    return {
        "variant_description": [description.strip()],
        "genome_build": genome_build.strip(),
        "select_transcripts": ["mane_select"],
    }


def _variant_cache_key(variant):
    serialized = json.dumps(variant, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(serialized.encode()).hexdigest()
    return f"variant-validator:result:v1:{digest}"


def _has_variant_result(response_data):
    return bool(variant_entries(response_data))


def _auth_state_from_credentials():
    if not EMAIL or not PASSWORD:
        raise VariantValidatorError("VariantValidator credentials are not configured.")
    id_token, refresh_token, session_cookie = get_initial_tokens(EMAIL, PASSWORD)
    return {
        "id_token": id_token,
        "refresh_token": refresh_token,
        "session_cookie": session_cookie,
        "expires_at": _token_expiry(id_token),
    }


def _refresh_auth_state(state):
    response = requests.get(
        REFRESH_URL,
        headers={"Authorization": f"Bearer {state['refresh_token']}"},
        cookies=(
            {"session": state["session_cookie"]}
            if state.get("session_cookie")
            else None
        ),
        timeout=_request_timeout(),
    )
    response.raise_for_status()
    id_token = response.json().get("userIDToken")
    if not id_token:
        raise VariantValidatorError(
            "VariantValidator refresh response did not contain an ID token."
        )
    session_cookie = response.cookies.get("session") or state.get("session_cookie")
    return {
        **state,
        "id_token": id_token,
        "session_cookie": session_cookie,
        "expires_at": _token_expiry(id_token),
    }


def _auth_state_is_current(state):
    return bool(
        state
        and state.get("id_token")
        and state.get("expires_at", 0) > time.time() + TOKEN_REFRESH_MARGIN
    )


def _get_auth_state(force_refresh=False):
    state = cache.get(AUTH_CACHE_KEY)
    if not force_refresh and _auth_state_is_current(state):
        return state

    with AUTH_LOCK:
        state = cache.get(AUTH_CACHE_KEY)
        if not force_refresh and _auth_state_is_current(state):
            return state

        lock_token = f"{threading.get_ident()}:{time.time()}"
        owns_lock = cache.add(AUTH_LOCK_KEY, lock_token, timeout=30)
        if not owns_lock:
            deadline = time.time() + 5
            while time.time() < deadline:
                time.sleep(0.05)
                state = cache.get(AUTH_CACHE_KEY)
                if _auth_state_is_current(state):
                    return state
            raise VariantValidatorError(
                "Timed out waiting for VariantValidator authentication refresh."
            )

        try:
            state = cache.get(AUTH_CACHE_KEY)
            if not force_refresh and _auth_state_is_current(state):
                return state
            if state and state.get("refresh_token"):
                try:
                    state = _refresh_auth_state(state)
                except (requests.RequestException, ValueError, VariantValidatorError):
                    state = _auth_state_from_credentials()
            else:
                state = _auth_state_from_credentials()
            cache.set(
                AUTH_CACHE_KEY,
                state,
                timeout=_cache_ttl(
                    "VARIANT_VALIDATOR_AUTH_CACHE_TTL", 6 * 24 * 60 * 60
                ),
            )
            return state
        finally:
            if cache.get(AUTH_LOCK_KEY) == lock_token:
                cache.delete(AUTH_LOCK_KEY)


def validate_variants(variants):
    """Validate variant descriptions, reusing cached per-variant API responses.

    Each input item requires description (or variant_description) and
    genome_build. Results are returned in the same order as the inputs.
    """
    normalized = [_normalize_variant(variant) for variant in variants]
    result_by_key = {}
    missing_by_key = {}

    for variant in normalized:
        key = _variant_cache_key(variant)
        if key in result_by_key or key in missing_by_key:
            continue
        cached_result = cache.get(key)
        if cached_result is not None:
            result_by_key[key] = cached_result
        else:
            missing_by_key[key] = variant

    for key, variant in missing_by_key.items():
        state = _get_auth_state()
        try:
            response_data = call_algorithm_api(
                state["id_token"],
                VARIANT_VALIDATOR_URL,
                [variant],
                state.get("session_cookie"),
            )
        except requests.HTTPError as error:
            if error.response is None or error.response.status_code not in (401, 403):
                raise
            state = _get_auth_state(force_refresh=True)
            response_data = call_algorithm_api(
                state["id_token"],
                VARIANT_VALIDATOR_URL,
                [variant],
                state.get("session_cookie"),
            )

        if not isinstance(response_data, dict):
            raise VariantValidatorError(
                "VariantValidator returned an unexpected response format."
            )
        ttl_setting = (
            "VARIANT_VALIDATOR_CACHE_TTL"
            if _has_variant_result(response_data)
            else "VARIANT_VALIDATOR_MISSING_CACHE_TTL"
        )
        default_ttl = (
            30 * 24 * 60 * 60
            if ttl_setting == "VARIANT_VALIDATOR_CACHE_TTL"
            else 10 * 60
        )
        cache.set(key, response_data, timeout=_cache_ttl(ttl_setting, default_ttl))
        result_by_key[key] = response_data

    return [result_by_key[_variant_cache_key(variant)] for variant in normalized]


def _clean_hgvs_genomic(hgvs_genomic):
    if not isinstance(hgvs_genomic, str) or not hgvs_genomic.strip():
        raise ValueError("Variant must be a non-empty HGVS string.")
    return hgvs_genomic.strip()


def _variant_request(hgvs_genomic):
    # Send the build that matches the chromosome accession; the response
    # includes the GRCh38 locus whichever build is sent.
    return {"description": hgvs_genomic, "genome_build": genome_build_for(hgvs_genomic)}


def get_validated_variant(hgvs_genomic):
    """Validate one HGVS genomic description (e.g. NC_000017.10:g.48275363C>A).

    It is sent with the build of its chromosome accession (genome_build_for),
    and the flat record gives its GRCh38 locus and MANE Select transcript.

    The full response is cached by validate_variants; this returns the flat
    record from summarise_variant. Raises VariantValidatorError when the
    API cannot be reached, and ValueError for an empty description.
    """
    hgvs_genomic = _clean_hgvs_genomic(hgvs_genomic)
    try:
        [response_data] = validate_variants([_variant_request(hgvs_genomic)])
    except requests.RequestException as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        detail = f", HTTP {status}" if status else ""
        raise VariantValidatorError(
            f"VariantValidator request failed ({type(error).__name__}{detail})."
        ) from error
    return summarise_variant(hgvs_genomic, response_data)


def get_cached_validated_variant(hgvs_genomic):
    """The flat record for a description already validated, or None.

    Never calls the API, so it is safe in a view: use it to show results that
    a warm-up command or an earlier search has cached.
    """
    hgvs_genomic = _clean_hgvs_genomic(hgvs_genomic)
    key = _variant_cache_key(_normalize_variant(_variant_request(hgvs_genomic)))
    cached = cache.get(key)
    return summarise_variant(hgvs_genomic, cached) if cached is not None else None


def get_validated_variants(hgvs_genomic_list):
    """Validate several HGVS genomic descriptions (see get_validated_variant).

    Returns {hgvs_genomic: record or None}. Duplicates are validated once.
    After the first failure, the remaining descriptions are answered from the
    cache only (None when not cached), so a slow or unavailable API costs one
    timeout, not one per variant.
    """
    if isinstance(hgvs_genomic_list, str):
        raise ValueError(
            "Pass a list of HGVS genomic descriptions; use get_validated_variant for one."
        )
    descriptions = list(
        dict.fromkeys(_clean_hgvs_genomic(item) for item in hgvs_genomic_list)
    )

    results = {}
    api_available = True

    for hgvs_genomic in descriptions:
        if api_available:
            try:
                results[hgvs_genomic] = get_validated_variant(hgvs_genomic)
                continue
            except VariantValidatorError as error:
                logger.warning(
                    "VariantValidator unavailable at %s: %s", hgvs_genomic, error
                )
                api_available = False
        results[hgvs_genomic] = get_cached_validated_variant(hgvs_genomic)
    return results


# Example Usage; ecluded from coverage reports.

if __name__ == "__main__":  # pragma: no cover
    # In a real application, you would store these tokens securely.
    # The ID token expires after 1 hour. The Refresh Token expires after 7 days.
    id_token, refresh_token, session_cookie = get_initial_tokens(
        EMAIL, PASSWORD
    )  # Note: session_cookie can be None if not set
    print("Initial ID Token obtained.")

    # You would typically check the expiry of the id_token before using it.
    # If expired, use new_id_token = refresh_id_token(refresh_token, session_cookie) to get a new one.

    algorithm_payload = [
        {
            "variant_description": ["NC_000017.10:g.48275363C>A"],
            "genome_build": "GRCh38",
            "select_transcripts": ["mane_select"],
        },
        {
            "variant_description": ["NC_000013.10:g.32929387T>C"],
            "genome_build": "GRCh37",
            "select_transcripts": ["mane"],
        },
        {
            "variant_description": ["NC_000002.11:g.73613030C>T"],
            "genome_build": "GRCh37",
            "select_transcripts": ["all"],
        },
        {
            "variant_description": ["NC_000023.10:g.33229673A>T"],
            "genome_build": "GRCh37",
            "select_transcripts": ["raw"],
        },
        {
            "variant_description": ["NC_000012.11:g.122064776dupG"],
            "genome_build": "GRCh38",
            "select_transcripts": ["mane_select"],
        },
        {
            "variant_description": ["NM_000088.3:c.589G>T"],
            "genome_build": "GRCh38",
            "select_transcripts": ["mane_select"],
        },
        {
            "variant_description": ["NM_007294.3:c.68_69del"],
            "genome_build": "GRCh38",
            "select_transcripts": ["mane"],
        },
        {
            "variant_description": ["NM_000546.6:c.215C>G"],
            "genome_build": "GRCh38",
            "select_transcripts": ["all"],
        },
        {
            "variant_description": ["NM_000492.4:c.1521_1523del"],
            "genome_build": "GRCh38",
            "select_transcripts": ["mane_select"],
        },
        {
            "variant_description": ["NM_000518.5:c.20A>T"],
            "genome_build": "GRCh38",
            "select_transcripts": ["mane_select"],
        },
    ]
    try:
        result = call_algorithm_api(
            id_token,
            VARIANT_VALIDATOR_URL,
            algorithm_payload,
            session_cookie,
        )
        print("\nAlgorithm Result:")
        print(result)
    except requests.exceptions.HTTPError as e:
        print(f"API call failed: {e.response.status_code} {e.response.text}")
