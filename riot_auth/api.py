import base64
import logging
from typing import Any, Dict

import requests
from django.conf import settings
from django.http import HttpResponseRedirect
from ninja import NinjaAPI, Schema
from ninja.errors import HttpError

logger = logging.getLogger(__name__)

api = NinjaAPI(title="Riot Auth API")


class TokenExchangeRequest(Schema):
    code: str
    code_verifier: str


@api.post("/api/exchange-token")
def exchange_token(request, payload: TokenExchangeRequest) -> Dict[str, Any]:
    if not settings.RIOT_CLIENT_ID or not settings.RIOT_CLIENT_SECRET:
        logger.error("Riot client credentials are not configured.")
        raise HttpError(500, "Server configuration is incomplete.")

    token_url = "https://auth.riotgames.com/api/v1/token"

    auth_str = f"{settings.RIOT_CLIENT_ID}:{settings.RIOT_CLIENT_SECRET}"
    auth_bytes = auth_str.encode("utf-8")
    auth_base64 = base64.b64encode(auth_bytes).decode("utf-8")

    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Authorization": f"Basic {auth_base64}",
    }

    payload_data = {
        "grant_type": "authorization_code",
        "code": payload.code,
        "redirect_uri": settings.RIOT_REDIRECT_URI,
        "code_verifier": payload.code_verifier,
    }

    try:
        response = requests.post(token_url, headers=headers, data=payload_data, timeout=10)
        response.raise_for_status()
        token_data = response.json()
        access_token = token_data.get("access_token")
        if not access_token:
            logger.error("Riot response missing access token: %s", token_data)
            raise HttpError(502, "Riot response did not include an access token.")

        userinfo_url = "https://americas.api.riotgames.com/riot/account/v1/accounts/me"
        user_headers = {"Authorization": f"Bearer {access_token}"}
        user_response = requests.get(userinfo_url, headers=user_headers, timeout=10)
        user_response.raise_for_status()
        return user_response.json()

    except requests.exceptions.HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else 502
        logger.exception("HTTP error while contacting Riot: %s", exc)
        raise HttpError(status_code, "Failed to exchange token or retrieve user info from Riot.")
    except requests.exceptions.RequestException as exc:
        logger.exception("Network error while contacting Riot: %s", exc)
        raise HttpError(502, "Network error while contacting Riot services.")
    except ValueError as exc:
        logger.exception("Invalid JSON response from Riot: %s", exc)
        raise HttpError(502, "Failed to parse response from Riot.")


@api.get("/login/riot")
def login_riot(request, code_challenge: str, code_challenge_method: str = "S256") -> HttpResponseRedirect:
    if not settings.RIOT_CLIENT_ID:
        logger.error("Riot client ID is not configured.")
        raise HttpError(500, "Server configuration is incomplete.")

    auth_url = (
        "https://auth.riotgames.com/authorize?response_type=code"
        f"&client_id={settings.RIOT_CLIENT_ID}"
        f"&redirect_uri={settings.RIOT_REDIRECT_URI}"
        f"&scope=openid"
        f"&code_challenge={code_challenge}"
        f"&code_challenge_method={code_challenge_method}"
    )
    return HttpResponseRedirect(auth_url)
