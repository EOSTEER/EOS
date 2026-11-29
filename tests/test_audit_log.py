"""Auditný log (scripts/audit.py) a skúška Claude API (scripts/ai/overenie_api.py).

Overuje, že udalosti na serveri sa zapíšu a že do logu nejde text e-mailu, chatu, adresa
zákazníka, heslo ani API kľúč. Všetko na fiktívnych dátach, Claude API, IMAP a SMTP sú
nahradené. Testy UI potrebujú `.[ui]`, inak sa preskočia.
"""
import io
import logging
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from scripts import audit as A
from scripts import gmail as G
from scripts import prevadzka as P
from scripts.ai import chat_client, hladanie_cien, overenie_api
from tests.test_prevadzka import PASSWORD, FakeIMAP, fiktivne_vlakno
from tests.validation_support import ROOT

try:
    from fastapi.testclient import TestClient

    from scripts.web.app import create_app
except ImportError:  # pragma: no cover - závisí od prostredia
    TestClient = None

ORIGIN = "https://eos.fiktivna-siet.ts.net"
SECRET_PROMPT = "Fiktívna tajná otázka o zákazke"


class FakeApiError(Exception):
    def __init__(self, status_code):
        super().__init__("fiktívna chyba s textom, ktorý do logu nepatrí")
        self.status_code, self.request_id = status_code, "req_fiktivne"


def fake_sdk(text="OK", error=None):
    sdk = SimpleNamespace(Anthropic=MagicMock(), APIError=FakeApiError)
    create = sdk.Anthropic.return_value.__enter__.return_value.messages.create
    if error:
        create.side_effect = error
    else:
        create.return_value = SimpleNamespace(content=[SimpleNamespace(type="text", text=text)],
                                              usage=SimpleNamespace(input_tokens=120, output_tokens=7))
    return sdk


class AuditFormatTests(unittest.TestCase):
    def test_values_cannot_forge_log_lines_and_are_bounded(self):
        self.assertEqual(A.value("a b\nINFO eos.audit: falosny"), "a_b_INFO_eos.audit:_falosny")
        self.assertEqual(A.value(""), "-")
        self.assertEqual(len(A.value("x" * 500)), A.MAX_VALUE)
        self.assertEqual(A.value("<m1@example.org>"), "<m1@example.org>")
        with self.assertLogs("eos.audit", "INFO") as logs:
            A.audit("skuska udalost", kto="owner@example.org", text="riadok\nďalší")
        self.assertEqual(logs.records[0].getMessage(), "skuska_udalost kto=owner@example.org text=riadok_ďalší")

    def test_configure_is_idempotent_and_falls_back_to_info(self):
        loggers = [logging.getLogger(name) for name in A.LOGGERS]
        saved = [(logger.level, logger.propagate, list(logger.handlers)) for logger in loggers]
        try:
            A.configure("NEZNAMA")
            A.configure()
            for logger in loggers:
                self.assertEqual(logger.level, logging.INFO)
                self.assertEqual(sum(getattr(h, A._HANDLER_FLAG, False) for h in logger.handlers), 1)
        finally:
            for logger, (level, propagate, handlers) in zip(loggers, saved):
                logger.setLevel(level)
                logger.propagate = propagate
                logger.handlers[:] = handlers

    def test_failed_gmail_login_is_logged_without_password(self):
        g = G.Gmail("firma@example.com", "zle heslo", lambda: FakeIMAP())
        with self.assertLogs("eos.audit", "INFO") as logs, self.assertRaises(G.GmailError):
            g.test()
        line = logs.records[0].getMessage()
        self.assertEqual(line, "gmail.connect mailbox=firma@example.com result=login_failed")
        self.assertNotIn("zleheslo", line)


class ChatClientLogTests(unittest.TestCase):
    def test_usage_is_counted_and_api_error_logged_without_content(self):
        usage = chat_client.new_usage()
        with patch.dict(sys.modules, {"anthropic": fake_sdk()}):
            chat_client.reply("fake-key", "fake-model", [{"role": "user", "content": SECRET_PROMPT}], usage=usage)
        self.assertEqual(usage, {"requests": 1, "input_tokens": 120, "output_tokens": 7})

        with patch.dict(sys.modules, {"anthropic": fake_sdk(error=FakeApiError(529))}), \
                self.assertLogs("scripts.ai.chat_client", "WARNING") as logs, \
                self.assertRaises(chat_client.ChatError):
            chat_client.reply("fake-key", "fake-model", [{"role": "user", "content": SECRET_PROMPT}])
        line = logs.records[0].getMessage()
        self.assertEqual(line, "Claude API zlyhalo: FakeApiError status=529 request_id=req_fiktivne")
        self.assertNotIn("fake-key", line)


@unittest.skipIf(TestClient is None, "chýba voliteľná závislosť .[ui]")
class WebAuditTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.intake, self.cfg = base / "intake", base / "cfg" / "gmail.json"
        self.imap = FakeIMAP(fiktivne_vlakno())
        self.app = create_app(ROOT, self.intake, base / "spravy", gmail_config=self.cfg,
                              imap_factory=lambda: self.imap, allowed_hosts={"eos.fiktivna-siet.ts.net"})
        self.store = P.Prevadzka(self.intake)
        self.enterContext(patch.dict(os.environ, {
            "EOS_SERVE_ORIGIN": ORIGIN, "EOS_MAIL_SENDERS": "owner@example.org",
            "EOS_CHAT_USERS": "owner@example.org", "ANTHROPIC_API_KEY": "fake-key", "EOS_CLAUDE_MODEL": "fake-model",
        }))
        self.client = TestClient(self.app, base_url=ORIGIN, follow_redirects=False, client=("127.0.0.1", 50000),
                                 headers={"origin": ORIGIN, "tailscale-user-login": "owner@example.org"})

    def tearDown(self):
        self._tmp.cleanup()

    def test_sent_quote_is_audited_without_recipient_or_body(self):
        G.save_config("firma@example.com", PASSWORD, self.cfg)
        self.store.save("ponuky", {"id": "cp-audit", "status": "draft", "items": [], "email": "recipient@example.org",
                                   "subject": "Fiktívny predmet", "gmail": {"messageId": "<original@example.org>"}})
        url = "/ponuka/cp-audit/odoslat"
        fingerprint = re.search(r'name="fingerprint" value="([a-f0-9]+)"', self.client.get(url).text)[1]
        with patch.object(G.smtplib, "SMTP_SSL"), self.assertLogs("eos.audit", "INFO") as logs:
            self.assertEqual(self.client.post(url, data={"fingerprint": fingerprint}).status_code, 303)
        line = logs.records[-1].getMessage()
        self.assertRegex(line, r"^mail\.send quote=cp-audit sender=owner@example\.org message_id=<\S+@\S+> result=ok$")
        self.assertNotIn("recipient@example.org", line)
        self.assertNotIn("Fiktívny", line)

    def test_chat_reply_is_audited_with_tokens_but_without_prompt(self):
        with patch.dict(sys.modules, {"anthropic": fake_sdk("Fiktívna odpoveď")}), \
                self.assertLogs("eos.audit", "INFO") as logs:
            self.assertEqual(self.client.post("/chat", data={"prompt": SECRET_PROMPT}).status_code, 303)
        line = logs.records[-1].getMessage()
        self.assertRegex(line, r"^chat\.reply user=owner@example\.org mode=form model=fake-model result=ok "
                               r"ms=\d+ requests=1 input_tokens=120 output_tokens=7$")
        self.assertNotIn("tajná", line)

        with patch.dict(sys.modules, {"anthropic": fake_sdk(error=FakeApiError(401))}), \
                self.assertLogs("scripts.ai.chat_client", "WARNING"), self.assertLogs("eos.audit", "INFO") as logs:
            self.assertEqual(self.client.post("/chat", data={"prompt": SECRET_PROMPT}).status_code, 303)
        self.assertIn("result=api_error", logs.records[-1].getMessage())

    def test_post_from_foreign_page_is_audited(self):
        with self.assertLogs("eos.audit", "INFO") as logs:
            response = self.client.post("/sklad/novy", data={"name": "x"}, headers={"origin": "https://cudzia.example.net"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(logs.records[0].getMessage(), "post.rejected reason=origin origin_host=cudzia.example.net")


class ApiCheckTests(unittest.TestCase):
    def run_check(self, env, sdk=None, argv=()):
        out = io.StringIO()
        modules = {"anthropic": sdk} if sdk else {}
        with patch.dict(os.environ, env, clear=True), patch.dict(sys.modules, modules), \
                patch.object(overenie_api.audit, "configure"), redirect_stdout(out):
            code = overenie_api.main(list(argv))
        return code, out.getvalue()

    def test_missing_settings_stop_before_any_call(self):
        code, out = self.run_check({"ANTHROPIC_API_KEY": "fake-key"})
        self.assertEqual(code, 2)
        self.assertIn("CHÝBA (EOS_CLAUDE_MODEL)", out)
        self.assertNotIn("fake-key", out)

    def test_successful_check_reports_usage_and_never_prints_key(self):
        sdk = fake_sdk()
        code, out = self.run_check({"ANTHROPIC_API_KEY": "fake-key", "EOS_CLAUDE_MODEL": "fake-model"}, sdk)
        self.assertEqual(code, 0)
        self.assertIn("tokeny vstup 120 / výstup 7", out)
        self.assertNotIn("fake-key", out)
        sent = sdk.Anthropic.return_value.__enter__.return_value.messages.create.call_args.kwargs
        self.assertEqual(sent["messages"], [{"role": "user", "content": overenie_api.PROMPT}])

    def test_api_failure_gives_exit_code_1(self):
        with self.assertLogs("scripts.ai.chat_client", "WARNING"):
            code, out = self.run_check({"ANTHROPIC_API_KEY": "fake-key", "EOS_CLAUDE_MODEL": "fake-model"},
                                       fake_sdk(error=FakeApiError(500)))
        self.assertEqual(code, 1)
        self.assertIn("niektorá skúška zlyhala", out)


class PriceSearchKeyTests(unittest.TestCase):
    def test_price_search_reads_systemd_credential_like_chat(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "anthropic_key").write_text("fake-credential-key\n")
            sdk = SimpleNamespace(Anthropic=MagicMock())
            with patch.dict(os.environ, {"CREDENTIALS_DIRECTORY": tmp}, clear=True), \
                    patch.dict(sys.modules, {"anthropic": sdk}):
                hladanie_cien._make_client()
        sdk.Anthropic.assert_called_once_with(api_key="fake-credential-key")

        with patch.dict(os.environ, {}, clear=True), patch.dict(sys.modules, {"anthropic": sdk}), \
                self.assertRaises(SystemExit):
            hladanie_cien._make_client()


if __name__ == "__main__":
    unittest.main()
