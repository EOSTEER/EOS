"""Prevádzkový a auditný log EOS na serveri. Iba štandardná knižnica.

Záznamy idú na štandardný chybový výstup, odkiaľ ich na serveri preberá journald
(`journalctl -u eos-ui`). Auditná udalosť je jeden riadok `udalosť kľúč=hodnota …`
na loggeri `eos.audit`.

Do logu nikdy nepatrí: text e-mailu ani chatu, adresa alebo meno zákazníka, heslo,
API kľúč ani token. Volajúci posiela iba ID záznamov, login zamestnanca a čísla.
Hodnoty sa skrátia a znaky mimo bezpečnej sady sa nahradia, takže vstup od
používateľa nevytvorí falošný riadok logu.
"""

from __future__ import annotations

import logging
import os
import re
import sys

AUDIT = logging.getLogger("eos.audit")
LOGGERS = ("eos", "scripts")
MAX_VALUE = 120
_UNSAFE = re.compile(r"[^\w.@:/+<>-]")
_HANDLER_FLAG = "_eos_handler"


def value(raw) -> str:
    """Bezpečný tvar hodnoty pre jeden riadok logu."""
    text = _UNSAFE.sub("_", str(raw))[:MAX_VALUE]
    return text or "-"


def audit(event: str, **fields) -> None:
    """Zapíše auditnú udalosť, napr. `audit("mail.send", quote="cp-1", result="ok")`."""
    parts = [value(event)] + [f"{value(key)}={value(raw)}" for key, raw in fields.items()]
    AUDIT.info("%s", " ".join(parts))


def configure(level: str | None = None) -> None:
    """Nastaví logy EOS (`EOS_LOG_LEVEL`, predvolene INFO). Opakované volanie nič nezdvojí."""
    name = (level or os.getenv("EOS_LOG_LEVEL", "INFO")).strip().upper()
    resolved = logging.getLevelName(name)
    if not isinstance(resolved, int):
        resolved = logging.INFO
    for logger_name in LOGGERS:
        logger = logging.getLogger(logger_name)
        logger.setLevel(resolved)
        logger.propagate = False
        if not any(getattr(handler, _HANDLER_FLAG, False) for handler in logger.handlers):
            handler = logging.StreamHandler(sys.stderr)
            handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
            setattr(handler, _HANDLER_FLAG, True)
            logger.addHandler(handler)
