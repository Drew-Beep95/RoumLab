import datetime as dt
from .config import YM

def parse_ym(s):
    m = YM.match(s or "")
    return (int(m.group(1)), int(m.group(2))) if m else None

def fmt_ym(t):
    return f"{t[0]:04d}-{t[1]:02d}"

def add_months(t, n):
    idx = t[0] * 12 + (t[1] - 1) + n
    return (idx // 12, idx % 12 + 1)

def months_between(a, b):
    """bilangan bulan dari a ke b (b - a)"""
    return (b[0] - a[0]) * 12 + (b[1] - a[1])

def ym_of(d):
    if isinstance(d, str):
        d = dt.date.fromisoformat(d)
    return (d.year, d.month)
