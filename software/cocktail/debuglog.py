"""Debug logging switch: when on, detailed DEBUG lines (scales, cup checks, moves, pumps, orders) reach stdout,
which systemd puts in the journal (`journalctl -u cocktail -f`)."""
from __future__ import annotations

import logging
import sys

ENABLED = False


def setup_logging() -> None:
    """Root logging to stdout (idempotent). DEBUG records pass the handler; the 'cocktail' logger level decides."""
    root = logging.getLogger()
    if not any(getattr(h, "_cocktail", False) for h in root.handlers):
        h = logging.StreamHandler(sys.stdout)
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        h.setLevel(logging.DEBUG)
        h._cocktail = True  # type: ignore[attr-defined]
        root.addHandler(h)
    if root.level > logging.INFO or root.level == logging.NOTSET:
        root.setLevel(logging.INFO)


def set_debug(on: bool) -> bool:
    global ENABLED
    ENABLED = bool(on)
    logging.getLogger("cocktail").setLevel(logging.DEBUG if ENABLED else logging.INFO)
    return ENABLED


def dbg(logger: logging.Logger, msg: str, *args) -> None:
    if ENABLED:
        logger.debug(msg, *args)
