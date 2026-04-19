from __future__ import annotations

import re

# Common ADT triggers (HL7 Table 0003 subset) — informational; mapping accepts any Axx pattern.
ADT_TRIGGER_EXAMPLES = frozenset(
    {
        "A01",
        "A02",
        "A03",
        "A04",
        "A05",
        "A06",
        "A07",
        "A08",
        "A09",
        "A10",
        "A11",
        "A12",
        "A13",
        "A14",
        "A15",
        "A16",
        "A17",
        "A18",
        "A20",
        "A21",
        "A22",
        "A23",
        "A24",
        "A25",
        "A26",
        "A27",
        "A28",
        "A29",
        "A30",
        "A31",
        "A32",
        "A33",
        "A34",
        "A35",
        "A36",
        "A37",
        "A38",
        "A39",
        "A40",
        "A41",
        "A42",
        "A43",
        "A44",
        "A45",
        "A46",
        "A47",
        "A48",
        "A49",
        "A50",
        "A51",
        "A52",
        "A53",
        "A54",
        "A55",
        "A60",
        "A61",
        "A62",
        "A63",
        "A64",
        "A65",
        "A66",
        "A67",
        "A68",
    }
)

_TRIGGER_RE = re.compile(r"^[A-Za-z][0-9]{2}$")


def is_plausible_adt_trigger(trigger: str) -> bool:
    t = (trigger or "").strip()
    return bool(_TRIGGER_RE.match(t))
