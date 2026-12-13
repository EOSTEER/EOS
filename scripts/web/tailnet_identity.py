"""Identita pre funkcie EOS s povolením podľa osoby (ADR-0026, ADR-0030).

Dve cesty, každá iba na svojej adrese:
- Tailscale Serve (`EOS_SERVE_ORIGIN`, `https://….ts.net`): login z hlavičky `Tailscale-User-Login`.
- Cloudflare Access (`EOS_CF_ORIGIN`): e-mail z podpísaného tokenu `Cf-Access-Jwt-Assertion`.
  Hlavičke s e-mailom sa neverí, platí iba overený podpis kľúčom Cloudflare.
"""

import logging
import os
import threading

from fastapi import HTTPException, Request
from urllib.parse import urlsplit

LOCAL = {"127.0.0.1", "::1"}
CERTS_LIFESPAN = 300
CERTS_TIMEOUT = 10

log = logging.getLogger(__name__)
_clients: dict[str, object] = {}
_clients_lock = threading.Lock()


def _origin_problem(request: Request, origin: str) -> str:
    """Prečo požiadavka nepatrí k adrese `origin`; prázdny reťazec, ak patrí.

    Musí prísť na danú adresu, POST z tej istej stránky a spojenie z loopbacku.
    """
    public = urlsplit(origin)
    host = request.headers.get("host", "").lower()
    if host != public.netloc.lower():
        return f"hlavička Host je „{host[:100]}“, čaká sa „{public.netloc.lower()}“"
    if request.method == "POST" and request.headers.get("origin") != origin:
        return "POST s iným Origin"
    if not request.client or request.client.host not in LOCAL:
        return f"spojenie z {request.client.host if request.client else '?'}, nie z loopbacku"
    return ""


def _origin_matches(request: Request, origin: str) -> bool:
    return not _origin_problem(request, origin)


def _mask(email: str) -> str:
    name, _, domain = email.partition("@")
    return f"{name[:1]}***@{domain}" if domain else "***"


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
        log.warning("EOS_CF_ACCESS_TEAM má neplatný tvar, Cloudflare Access je vypnutý.")
        return ""
    token = request.headers.get("cf-access-jwt-assertion", "")
    problem = _origin_problem(request, origin)
    if problem:
        # Bez tokenu je to bežná požiadavka cez Tailscale alebo lokálne, tú nehlásime.
        if token:
            log.warning("Cloudflare Access: požiadavka odmietnutá, %s.", problem)
        return ""
    if not token:
        log.warning("Cloudflare Access: na %s prišla požiadavka bez Cf-Access-Jwt-Assertion.", public.netloc)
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
        log.warning("Cloudflare Access: token odmietnutý (%s).", type(exc).__name__)
        return ""
    email = claims.get("email")
    return email if isinstance(email, str) else ""


_reported: set[tuple[str, str]] = set()


def authorized_user(request: Request, setting: str) -> str | None:
    tailscale = _tailscale_login(request).strip().casefold()
    login = tailscale or _cloudflare_login(request).strip().casefold()
    allowed = {email.strip() for email in os.getenv(setting, "").casefold().split(",")}
    if login and login in allowed:
        return login
    if login and not tailscale and (login, setting) not in _reported:
        _reported.add((login, setting))  # raz za beh, nie pri každej stránke
        log.warning("Cloudflare Access: %s nie je v %s.", _mask(login), setting)
    return None


# Oprávnenia na zmeny podľa nastavenia firmy (spoločný dotazník, otázky 28, 41 a 52). Každé je zoznam e-mailov
# oddelený čiarkou. Kým nastavenie na serveri nie je, zmenu smie každý prihlásený (prechodné obdobie).
PERMISSIONS = {
    "EOS_MATERIAL_PRICES": "meniť ceny materiálu (stránka Ceny)",
    "EOS_ACTUAL_TIMES": "zapisovať skutočné časy operácií",
    "EOS_LASER_APPROVERS": "schvaľovať laserové diely na výrobu",
    "EOS_LASER_RATES": "meniť laserové sadzby a profily",
}


def require_permission(request: Request, setting: str) -> None:
    """403, ak je oprávnenie nastavené a prihlásený používateľ v ňom nie je."""
    if setting in os.environ and not authorized_user(request, setting):
        raise HTTPException(403, "Na túto zmenu nemáš povolenie.")
