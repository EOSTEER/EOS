"""ADR-0040: zhoda návrhu ceny EOS so schválenou cenou ponuky (spoločný dotazník, otázka 4). Ceny sú fiktívne."""
import unittest
from datetime import date

from scripts.calc import zhoda as ZH


def ponuka(id_, den, status="sent", navrh=None, cena=100.0):
    q = {"id": id_, "number": id_, "status": status, "createdAt": f"{den}T08:00:00Z",
         "items": [{"name": "Fiktívny diel", "qty": 2, "unitPrice": cena / 2}]}
    if navrh is not None:
        q["eosProposal"] = {"totalEur": navrh, "unitEur": navrh / 2, "qty": 2, "at": f"{den}T08:00:00Z", "jobRef": "JOB-2026-9001"}
    return q


class ZhodaTests(unittest.TestCase):
    DNES = date(2026, 6, 30)

    def test_counts_only_approved_quotes_in_window_and_missing_proposal_is_outside(self):
        v = ZH.vyhodnot([
            ponuka("a", "2026-04-01", navrh=104),          # +4 % v rozmedzí
            ponuka("b", "2026-05-01", navrh=94),           # −6 % mimo
            ponuka("c", "2026-06-01"),                     # bez návrhu EOS = mimo
            ponuka("d", "2026-06-02", status="draft", navrh=100),   # koncept sa nepočíta
            ponuka("e", "2026-01-01", navrh=100),          # mimo obdobia 90 dní
        ], dnes=self.DNES)
        self.assertEqual([r["id"] for r in v["riadky"]], ["a", "b", "c"])
        self.assertEqual((v["pocet"], v["vRozmedzi"], v["bezNavrhu"]), (3, 1, 1))
        self.assertAlmostEqual(v["riadky"][0]["odchylka"], 0.04)
        self.assertFalse(v["splnene"])

    def test_criterion_needs_share_and_full_period(self):
        ok = [ponuka(f"q{i}", "2026-04-01", navrh=100) for i in range(19)] + [ponuka("x", "2026-04-01", navrh=200)]
        self.assertEqual(ZH.vyhodnot(ok, dnes=self.DNES)["podiel"], 0.95)
        self.assertTrue(ZH.vyhodnot(ok, dnes=self.DNES)["splnene"])
        self.assertFalse(ZH.vyhodnot(ok, dnes=date(2026, 5, 1))["splnene"])   # iba 30 dní porovnania
        self.assertFalse(ZH.vyhodnot(ok + [ponuka("y", "2026-04-02")], dnes=self.DNES)["splnene"])
        self.assertEqual(ZH.vyhodnot([], dnes=self.DNES)["podiel"], None)
