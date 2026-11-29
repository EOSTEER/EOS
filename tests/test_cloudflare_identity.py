"""ADR-0030: identita cez Cloudflare Access na fiktívnej doméne s vlastným RSA kľúčom.

Kľúče Cloudflare nahrádza falošná sada kľúčov, nič sa nikam nepripája. Pravidlo sa overuje
cez stránku `/chat`: povolený používateľ dostane 200, ostatní 403. Bez `.[ui,cloudflare]` sa preskočí.
"""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.validation_support import ROOT

try:
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    from fastapi.testclient import TestClient

    from scripts.web import tailnet_identity
    from scripts.web.app import create_app
except ImportError:  # pragma: no cover - závisí od prostredia
    TestClient = None

ORIGIN = "https://eos.fiktivna-domena.sk"
TEAM = "fiktivny-tim"
AUD = "fiktivny-aud-9001"
ISSUER = f"https://{TEAM}.cloudflareaccess.com"
OWNER = "owner@example.org"


@unittest.skipIf(TestClient is None, "chýba .[ui,cloudflare] (pip install -e '.[ui,cloudflare]')")
class CloudflareAccessIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = jwt.algorithms.RSAAlgorithm.to_jwk(cls.key.public_key(), as_dict=True)
        cls.jwks = {"keys": [{**public, "kid": "kluc-1", "alg": "RS256", "use": "sig"}]}

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.enterContext(patch.dict(os.environ, {
            "EOS_CF_ORIGIN": ORIGIN, "EOS_CF_ACCESS_TEAM": TEAM, "EOS_CF_ACCESS_AUD": AUD,
            "EOS_CHAT_USERS": OWNER, "ANTHROPIC_API_KEY": "fake-key", "EOS_CLAUDE_MODEL": "fake-model",
        }))
        self.enterContext(patch.dict(tailnet_identity._clients, clear=True))
        self.enterContext(patch.object(tailnet_identity, "_reported", set()))
        self.enterContext(patch.object(jwt.PyJWKClient, "fetch_data", return_value=self.jwks))
        self.app = create_app(ROOT, base / "intake", base / "spravy")

    def tearDown(self):
        self._tmp.cleanup()

    def token(self, key=None, kid="kluc-1", **overrides):
        now = int(time.time())
        claims = {"aud": [AUD], "iss": ISSUER, "email": OWNER, "iat": now, "exp": now + 600, **overrides}
        claims = {k: v for k, v in claims.items() if v is not None}
        return jwt.encode(claims, key or self.key, algorithm="RS256", headers={"kid": kid})

    def chat(self, headers, client=("127.0.0.1", 50000), base_url=ORIGIN):
        return TestClient(self.app, base_url=base_url, client=client).get("/chat", headers=headers)

    def test_signed_token_for_allowed_email_opens_chat(self):
        response = self.chat({"cf-access-jwt-assertion": self.token()})
        self.assertEqual(response.status_code, 200)
        self.assertIn("Claude", response.text)

    def test_rejected_tokens_and_requests_do_not_open_chat(self):
        expired = int(time.time()) - 3600
        cases = {
            "chýba token": {},
            "podpis iným kľúčom": {"cf-access-jwt-assertion": self.token(key=self.other_key)},
            "iná aplikácia (aud)": {"cf-access-jwt-assertion": self.token(aud=["ina-aplikacia"])},
            "iný tím (iss)": {"cf-access-jwt-assertion": self.token(iss="https://iny-tim.cloudflareaccess.com")},
            "expirovaný token": {"cf-access-jwt-assertion": self.token(iat=expired - 600, exp=expired)},
            "bez exp": {"cf-access-jwt-assertion": self.token(exp=None)},
            "e-mail mimo zoznamu": {"cf-access-jwt-assertion": self.token(email="iny@example.org")},
            "neznámy kid": {"cf-access-jwt-assertion": self.token(kid="neznamy")},
            "nepodpísaný token (alg none)": {"cf-access-jwt-assertion": jwt.encode(
                {"aud": [AUD], "iss": ISSUER, "email": OWNER, "iat": int(time.time()), "exp": int(time.time()) + 600},
                None, algorithm="none")},
            "iba hlavička s e-mailom": {"cf-access-authenticated-user-email": OWNER},
            "Tailscale hlavička na doméne Cloudflare": {"tailscale-user-login": OWNER},
        }
        for name, headers in cases.items():
            with self.subTest(name):
                self.assertEqual(self.chat(headers).status_code, 403)

    def test_valid_token_is_rejected_outside_loopback_or_on_other_host(self):
        headers = {"cf-access-jwt-assertion": self.token()}
        with self.subTest("spojenie mimo loopbacku"):
            self.assertEqual(self.chat(headers, client=("203.0.113.5", 50000)).status_code, 403)
        with self.subTest("iná adresa"):
            self.assertEqual(self.chat(headers, base_url="https://ina-domena.example.org").status_code, 403)

    def test_rejection_reason_is_logged_without_token_or_full_email(self):
        """Server beží s log_level=warning, dôvod odmietnutia musí byť na úrovni WARNING (SERVER.md)."""
        token = self.token(email="iny@example.org")
        cases = {
            "iná hlavička Host": (dict(headers={"cf-access-jwt-assertion": self.token()},
                                       base_url="https://localhost:8000"), "hlavička Host"),
            "mimo loopbacku": (dict(headers={"cf-access-jwt-assertion": self.token()},
                                    client=("203.0.113.5", 50000)), "nie z loopbacku"),
            "bez tokenu": (dict(headers={}), "bez Cf-Access-Jwt-Assertion"),
            "zlý podpis": (dict(headers={"cf-access-jwt-assertion": self.token(key=self.other_key)}), "InvalidSignatureError"),
            "e-mail mimo zoznamu": (dict(headers={"cf-access-jwt-assertion": token}), "i***@example.org nie je v EOS_CHAT_USERS"),
        }
        for name, (request, reason) in cases.items():
            with self.subTest(name), self.assertLogs(tailnet_identity.log, "WARNING") as logs:
                self.assertEqual(self.chat(**request).status_code, 403)
            text = "\n".join(logs.output)
            self.assertIn(reason, text)
            self.assertNotIn(token, text)
            self.assertNotIn("iny@example.org", text)

    def test_requests_without_cloudflare_token_on_other_host_are_not_logged(self):
        with self.assertNoLogs(tailnet_identity.log, "WARNING"):
            self.assertEqual(self.chat({}, base_url="https://eos.fiktivna-siet.ts.net").status_code, 403)

    def test_cloudflare_path_is_off_without_complete_settings(self):
        headers = {"cf-access-jwt-assertion": self.token()}
        for missing in ("EOS_CF_ORIGIN", "EOS_CF_ACCESS_TEAM", "EOS_CF_ACCESS_AUD"):
            with self.subTest(missing), patch.dict(os.environ, {missing: ""}):
                self.assertEqual(self.chat(headers).status_code, 403)

    def test_post_from_cloudflare_domain_needs_same_origin(self):
        client = TestClient(self.app, base_url=ORIGIN, client=("127.0.0.1", 50000))
        headers = {"cf-access-jwt-assertion": self.token()}
        form = {"topic": "Fiktívna téma", "text": "Fiktívny text"}
        with patch.dict(os.environ, {"EOS_NASTENKA_AUTORI": f"{OWNER}:robino"}):
            ok = client.post("/chat/navrh", data=form, headers={**headers, "origin": ORIGIN}, follow_redirects=False)
            foreign = client.post("/chat/navrh", data=form, headers={**headers, "origin": "https://cudzia.example.org"},
                                  follow_redirects=False)
        self.assertEqual(ok.status_code, 303)
        self.assertEqual(foreign.status_code, 403)


if __name__ == "__main__":
    unittest.main()
