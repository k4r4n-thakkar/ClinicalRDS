from __future__ import annotations

from hl7apy.parser import parse_message


def normalize_hl7_separators(raw: str) -> str:
    """HL7 v2 uses \\r between segments; accept \\n from files and normalize."""
    text = raw.replace("\r\n", "\r").replace("\n", "\r")
    if not text.endswith("\r"):
        text = text + "\r"
    return text


def parse_hl7_text(raw: str):
    """Parse HL7 text into an hl7apy Message, after separator normalization."""
    text = normalize_hl7_separators(raw)
    return parse_message(text)


def looks_like_adt(message) -> bool:
    """Cheap check that MSH-9 names an ADT message type."""
    try:
        msh = message.MSH
    except Exception:
        return False
    m9 = getattr(msh, "msh_9", None)
    if m9 is None:
        return False
    er = m9.to_er7()
    return er.upper().startswith("ADT")
