"""
Report of values a PDK run takes from somewhere other than the run's PDK.

use(kind, item, blocks, value, source) logs one warning per missing item and
records it in `fallbacks`; 012 writes that list to the output JSON key
`pdk_fallbacks`. A repeated call for the same (kind, item) adds its blocks to
the existing entry without a second warning.
"""
from __future__ import annotations

from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

logger = get_logger(__name__, DEBUG)

fallbacks: list[dict] = []


def use(kind: str, item: str, blocks: list[str], value, source: str):
    """Record that `item` of `kind` is missing for `blocks`; return `value` (taken from `source`)."""
    for entry in fallbacks:
        if entry["kind"] == kind and entry["item"] == item:
            entry["blocks"] += [b for b in blocks if b not in entry["blocks"]]
            return value
    fallbacks.append({"kind": kind, "item": item, "blocks": list(blocks),
                      "value": value, "source": source})
    logger.warning("PDK fallback: %s %s missing for %s — using %s from %s",
                   kind, item, ", ".join(blocks), value, source)
    return value
