"""Tiny translation layer (English / Ukrainian).

Source strings are English. Ukrainian templates use {0}, {1}... in the order of the
English %s / %d placeholders, so word order can differ. Rendered text is matched
against the templates, which means the game code itself stays language-agnostic."""
import re

lang = "en"
MISSED = set()          # strings that had no translation (used by tests)
_cache = {}
_exact = {}
_patterns = []
_ready = False

TOKEN = re.compile(r"%[sd]|\{k\}")


def _build():
    global _ready
    from .uk import TR, NAMES
    for en, uk in TR + [(k, v) for k, v in NAMES] + [(k.upper(), v.upper()) for k, v in NAMES]:
        if TOKEN.search(en):
            parts, last = [], 0
            for m in TOKEN.finditer(en):
                parts.append(re.escape(en[last:m.start()]))
                parts.append(r"(\d+)" if m.group() == "%d" else r"(.+?)")
                last = m.end()
            parts.append(re.escape(en[last:]))
            _patterns.append((len(TOKEN.sub("", en)), re.compile("".join(parts), re.S), uk))
        else:
            _exact[en] = uk
    _patterns.sort(key=lambda p: -p[0])
    _ready = True


def set_lang(code):
    global lang
    lang = code if code in ("en", "uk") else "en"
    _cache.clear()


def _arg(g):
    if g.isdigit():
        return int(g)
    r = _exact.get(g)
    return r if r is not None else t(g)


def t(s):
    if lang == "en" or not isinstance(s, str) or len(s) < 2 or s.isdigit():
        return s
    r = _cache.get(s)
    if r is not None:
        return r
    if not _ready:
        _build()
    r = _exact.get(s)
    if r is None:
        r = s
        for _, rx, uk in _patterns:
            m = rx.fullmatch(s)
            if m:
                try:
                    r = uk.format(*[_arg(g) for g in m.groups()])
                except Exception:
                    r = s
                break
    if r == s and re.search(r"[A-Za-z]{3,}", s):
        MISSED.add(s)
    if len(_cache) > 4000:
        _cache.clear()
    _cache[s] = r
    return r
