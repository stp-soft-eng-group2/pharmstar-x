import base64
import json
import os

import requests

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pharmstarx.settings")

from django.conf import settings

# --- Configuration ---
EMAIL = settings.VARIANT_VALIDATOR_EMAIL
PASSWORD = settings.VARIANT_VALIDATOR_PASSWORD

VARIANT_VALIDATOR_URL = "https://shaipup.com/market/shaip/variantvalidator?owner=VariantValidator&shaip=rest-variantvalidator2"


def get_initial_tokens(email, password):
    """Gets the initial ID Token, Refresh Token, and Session Cookie."""
    token_url = "https://shaipup.com/market/token"
    credentials = f"{email}:{password}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    headers = {"Authorization": f"Basic {encoded_credentials}"}

    response = requests.get(token_url, headers=headers)
    response.raise_for_status()  # Raises an exception for bad responses

    id_token = response.headers.get("Authorization", "").replace("Bearer ", "")
    refresh_token = response.json().get("refreshToken")
    session_cookie = response.cookies.get("session")

    return id_token, refresh_token, session_cookie


def refresh_id_token(refresh_token, session_cookie):
    """Uses the Refresh Token to get a new ID Token."""
    refresh_url = "https://shaipup.com/market/refreshtoken"  # The authorisationURL
    headers = {"Authorization": f"Bearer {refresh_token}"}
    cookies = {"session": session_cookie}

    response = requests.get(refresh_url, headers=headers, cookies=cookies)
    response.raise_for_status()

    new_id_token = response.json().get("userIDToken")
    return new_id_token


def call_algorithm_api(id_token, algorithm_url, payload, session_cookie):
    """Calls the target algorithm API with the ID Token."""
    headers = {
        "Authorization": f"Bearer {id_token}",
        "Content-Type": "application/json",
    }
    cookies = {"session": session_cookie}

    response = requests.post(
        algorithm_url, headers=headers, cookies=cookies, data=json.dumps(payload)
    )
    response.raise_for_status()
    return response.json()


# --- Example Usage ---
if __name__ == "__main__":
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
            "https://shaipup.com/market/shaip/variantvalidator?owner=VariantValidator&shaip=rest-variantvalidator2",
            algorithm_payload,
            session_cookie,
        )
        print("\nAlgorithm Result:")
        print(result)
    except requests.exceptions.HTTPError as e:
        print(f"API call failed: {e.response.status_code} {e.response.text}")
