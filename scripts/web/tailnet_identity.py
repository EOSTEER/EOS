"""Identita pre funkcie EOS s povolením podľa osoby (ADR-0026, ADR-0030).

Dve cesty, každá iba na svojej adrese:
- Tailscale Serve (`EOS_SERVE_ORIGIN`, `https://….ts.net`): login z hlavičky `Tailscale-User-Login`.
- Cloudflare Access (`EOS_CF_ORIGIN`): e-mail z podpísaného tokenu `Cf-Access-Jwt-Assertion`.
  Hlavičke s e-mailom sa neverí, platí iba overený podpis kľúčom Cloudflare.
"""

import logging
import os
import threading

from fastapi import Request
from urllib.parse import urlsplit

LOCAL = {"127.0.0.1", "::1"}
CERTS_LIFESPAN = 300
CERTS_TIMEOUT = 10

log = logging.getLogger(__name__)
_clients: dict[str, object] = {}
_clients_lock = threading.Lock()


def _origin_matches(request: Request, origin: str) -> bool:
    """Požiadavka prišla na danú adresu, POST z tej istej stránky, spojenie z loopbacku."""
    public = urlsplit(origin)
    if request.headers.get("host", "").lower() != public.netloc.lower():
        return False
    if request.method == "POST" and request.headers.get("origin") != origin:
        return False
    return bool(request.client) and request.client.host in LOCAL


def _tailscale_login(request: Request) -> str:
    origin = os.getenv("EOS_SERVE_ORIGIN", "").rstrip("/")
    public = urlsplit(origin)
    if public.scheme != "https" or not public.hostname or not public.hostname.endswith(".ts.net"):
        return ""
    if not _origin_matches(request, origin):
        return ""
    return request.headers.get("tailscale-user-login", "")


def _jwk_client(team: str):
    """Jeden klient kľúčov na tím; kľúče drží v pamäti a pri neznámom `kid` ich stiahne znova."""
    with _clients_lock:
        client = _clients.get(team)
        if client is None:
            import jwt
            client = jwt.PyJWKClient(f"https://{team}.cloudflareaccess.com/cdn-cgi/access/certs",
                                     lifespan=CERTS_LIFESPAN, timeout=CERTS_TIMEOUT)
            _clients[team] = client
        return client


def _cloudflare_login(request: Request) -> str:
    origin = os.getenv("EOS_CF_ORIGIN", "").rstrip("/")
    team = os.getenv("EOS_CF_ACCESS_TEAM", "").strip().lower()
    audience = os.getenv("EOS_CF_ACCESS_AUD", "").strip()
    public = urlsplit(origin)
    if public.scheme != "https" or not public.hostname or not team or not audience:
        return ""
    if not team.replace("-", "").isalnum():
        return ""
    if not _origin_matches(request, origin):
        return ""
    token = request.headers.get("cf-access-jwt-assertion", "")
    if not token:
        return ""
    try:
        import jwt
    except ImportError:
        log.warning("Cloudflare Access je nastavený, ale chýba PyJWT (pip install -e '.[cloudflare]').")
        return ""
    try:
        key = _jwk_client(team).get_signing_key_from_jwt(token)
        claims = jwt.decode(token, key.key, algorithms=["RS256"], audience=audience,
                            issuer=f"https://{team}.cloudflareaccess.com",
                            options={"require": ["exp", "iat", "aud", "iss"]})
    except jwt.PyJWTError as exc:
        log.info("Token Cloudflare Access odmietnutý: %s", type(exc).__name__)
        return ""
    email = claims.get("email")
    return email if isinstance(email, str) else ""


def authorized_user(request: Request, setting: str) -> str | None:
    login = (_tailscale_login(request) or _cloudflare_login(request)).strip().casefold()
    allowed = {email.strip() for email in os.getenv(setting, "").casefold().split(",")}
    return login if login and login in allowed else None
