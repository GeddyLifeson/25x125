"""CSV cells that are safe to open in a spreadsheet (formula injection)."""

FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(v):
    """Text starting with = + - @ tab or CR gets a leading ' so a spreadsheet shows it instead of running it.
    Numbers pass through unchanged, so negative amounts stay numbers."""
    return "'" + v if isinstance(v, str) and v.startswith(FORMULA_START) else v


def read_cell(v: str) -> str:
    """Undo safe_cell on import, so an exported file reads back unchanged."""
    return v[1:] if v.startswith("'") and v[1:].startswith(FORMULA_START) else v
