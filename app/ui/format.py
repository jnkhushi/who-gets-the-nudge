"""How numbers are written everywhere in the app."""
MINUS = "\u2212"


def money(v, digits=2):
    text = f"{abs(v):,.{digits}f}"
    return f"{MINUS if v < 0 and float(text.replace(',', '')) else ''}${text}"


def money0(v):
    return money(v, 0)


def percent(v, digits=1):
    return f"{v * 100:.{digits}f}%"


def points(v, digits=1):
    text = f"{abs(v) * 100:.{digits}f}"
    return f"{MINUS if v < 0 and float(text) else ''}{text} pts"


def lift(v):
    n = round(v * 100)
    return f"{'+' if n > 0 else MINUS if n < 0 else ''}{abs(n)}%"


def signed(text):
    return text if text.startswith(MINUS) else f"+{text}"


def p_value(p):
    return "&lt;0.0001" if p < 0.0001 else f"{p:.4f}"


def span(lo, hi, fmt):
    """An interval as text, with the unit written once."""
    a, b = fmt(lo), fmt(hi)
    return f"{a.removesuffix(' pts')} to {b}"
