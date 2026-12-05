"""Profily laseru s verziami (ADR-0037).

Profil = sadzby jedného stroja (`internal`) alebo cenník dodávateľa (`supplier`) vo formáte
laser_sadzby.schema.json. Každé uloženie vytvorí novú verziu `profily/<id>/v<NNNN>.json`;
uložená verzia sa už nemení, takže cena sa dá kedykoľvek zopakovať s tou istou verziou.
Starší súbor `sadzby.json` (ADR-0036) sa prevezme ako verzia 1 profilu `predvoleny`.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from . import laser as L

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
VERSION_RE = re.compile(r"^v(\d{4})\.json$")
KINDS = {"internal": "Vlastný stroj", "supplier": "Dodávateľ"}
LEGACY_ID = "predvoleny"


class Profiles:
    def __init__(self, laser_dir: Path):
        self.root = laser_dir / "profily"
        self.legacy = laser_dir / "sadzby.json"

    def _migrate(self) -> None:
        if self.legacy.is_file() and not self.root.exists():
            rates = L.load_rates(self.legacy)
            rates["profile"] = {"id": LEGACY_ID, "name": "Predvolený profil", "kind": "internal", "version": 1,
                                "validFrom": None}
            self._write(LEGACY_ID, 1, rates)

    def _write(self, profile_id: str, version: int, rates: dict) -> None:
        errors = L.format_errors(rates)
        if errors:
            raise ValueError("; ".join(errors[:5]))
        folder = self.root / profile_id
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"v{version:04d}.json"
        with open(target, "x", encoding="utf-8") as f:  # nikdy neprepíše uloženú verziu
            json.dump(rates, f, ensure_ascii=False, indent=1)

    def versions(self, profile_id: str) -> list[int]:
        if not ID_RE.fullmatch(profile_id):
            return []
        folder = self.root / profile_id
        if not folder.is_dir():
            return []
        return sorted(int(m.group(1)) for p in folder.iterdir() if (m := VERSION_RE.fullmatch(p.name)))

    def get(self, profile_id: str, version: int | None = None) -> dict:
        """Profil v danej verzii, bez verzie najnovší. KeyError, keď neexistuje."""
        self._migrate()
        known = self.versions(profile_id)
        if not known or (version is not None and version not in known):
            raise KeyError(profile_id)
        return L.load_rates(self.root / profile_id / f"v{(version or known[-1]):04d}.json")

    def list(self, kind: str | None = None) -> list[dict]:
        """Najnovšie verzie všetkých profilov (iba hlavička profilu)."""
        self._migrate()
        if not self.root.is_dir():
            return []
        out = []
        for folder in sorted(self.root.iterdir()):
            if folder.is_dir() and self.versions(folder.name):
                rates = self.get(folder.name)
                meta = {**rates["profile"], "updated": rates.get("updated"), "updatedBy": rates.get("updatedBy"),
                        "materials": len(rates["materials"])}
                if kind is None or meta["kind"] == kind:
                    out.append(meta)
        return out

    def create(self, name: str, kind: str, who: str | None) -> str:
        if kind not in KINDS or not name.strip():
            raise ValueError("Profil potrebuje názov a druh (vlastný stroj alebo dodávateľ).")
        taken = {p.name for p in self.root.iterdir()} if self.root.is_dir() else set()
        profile_id = L.slug(name, taken)
        rates = L.empty_rates()
        rates["profile"] = {"id": profile_id, "name": name.strip()[:120], "kind": kind, "version": 1,
                            "validFrom": date.today().isoformat()}
        self._write(profile_id, 1, L.save_stamp(rates, who))
        return profile_id

    def save(self, profile_id: str, rates: dict, who: str | None) -> int:
        """Uloží zmenené sadzby ako novú verziu a vráti jej číslo."""
        current = self.get(profile_id)
        version = self.versions(profile_id)[-1] + 1
        rates = {**rates, "profile": {**current["profile"], "version": version, "validFrom": date.today().isoformat()}}
        self._write(profile_id, version, L.save_stamp(rates, who))
        return version
