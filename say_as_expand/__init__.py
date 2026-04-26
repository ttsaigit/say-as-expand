"""SSML <say-as> preprocessing.

Expands <say-as interpret-as="..."> tags to natural-language text before TTS.
Self-contained for English; uses num2words when available for other languages.

Usage:
    from say_as_expand import expand_say_as
    text = expand_say_as(raw_text, language='en')

Supported interpret-as values:
    cardinal     "1234"        -> "one thousand two hundred thirty-four"
    ordinal      "5"           -> "fifth"
    date         "2026-04-26"  -> "April twenty-sixth, twenty twenty-six"
                 "12/05/2026"  -> "December fifth, twenty twenty-six"  (US fmt by default)
                 "5/12/2026"   -> "twelfth of May, twenty twenty-six"  (when format="dmy")
    time         "14:30"       -> "two thirty PM"
                 "09:05:30"    -> "nine oh five and thirty seconds AM"
    telephone    "+1-555-0123" -> "plus one five five five zero one two three"
    currency     "$1,234.56"   -> "one thousand two hundred thirty-four dollars and fifty-six cents"
                                  (currency code via attribute: currency="USD" / "EUR" / etc.)
    spell-out    "NASA"        -> "N A S A"
    characters   (alias for spell-out)

Tags without a recognized interpret-as fall through unchanged. If the inner
content can't be parsed (e.g. a malformed date), the original string survives
so the caller never gets an empty utterance.

This module is intentionally dependency-light — no XML parser, no external
libs except optional num2words. Designed to be extracted to a standalone repo
(`tts-ai/say-as-expand`) without modification.
"""
from __future__ import annotations

import re
from typing import Callable, Optional

try:
    from num2words import num2words as _num2words  # type: ignore
    _HAS_NUM2WORDS = True
except ImportError:
    _HAS_NUM2WORDS = False


_TAG_RE = re.compile(
    r'<say-as\b([^>]*)>(.*?)</say-as>',
    re.IGNORECASE | re.DOTALL,
)
_ATTR_RE = re.compile(r'(\w[\w-]*)\s*=\s*"([^"]*)"')


def expand_say_as(text: str, language: str = 'en') -> str:
    """Expand all <say-as> tags in text. Returns text with tags replaced."""
    if not text or '<say-as' not in text.lower():
        return text

    def _replace(match: re.Match) -> str:
        attrs_blob = match.group(1) or ''
        inner = (match.group(2) or '').strip()
        attrs = dict(_ATTR_RE.findall(attrs_blob))
        interpret_as = (attrs.get('interpret-as') or '').lower()
        handler = _HANDLERS.get(interpret_as)
        if handler is None:
            return inner
        try:
            expanded = handler(inner, language, attrs)
        except Exception:
            return inner
        return expanded if expanded else inner

    return _TAG_RE.sub(_replace, text)


# --- Number helpers ---------------------------------------------------------

_EN_ONES = (
    'zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight',
    'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen',
    'sixteen', 'seventeen', 'eighteen', 'nineteen',
)
_EN_TENS = (
    '', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy',
    'eighty', 'ninety',
)
_EN_ORDINAL_REPLACE = {
    'one': 'first', 'two': 'second', 'three': 'third', 'five': 'fifth',
    'eight': 'eighth', 'nine': 'ninth', 'twelve': 'twelfth',
}


def _en_cardinal(n: int) -> str:
    if n < 0:
        return 'negative ' + _en_cardinal(-n)
    if n < 20:
        return _EN_ONES[n]
    if n < 100:
        tens, ones = divmod(n, 10)
        return _EN_TENS[tens] + ('-' + _EN_ONES[ones] if ones else '')
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        out = _EN_ONES[hundreds] + ' hundred'
        if rest:
            out += ' ' + _en_cardinal(rest)
        return out
    if n < 1_000_000:
        thousands, rest = divmod(n, 1000)
        out = _en_cardinal(thousands) + ' thousand'
        if rest:
            out += ' ' + _en_cardinal(rest)
        return out
    if n < 1_000_000_000:
        millions, rest = divmod(n, 1_000_000)
        out = _en_cardinal(millions) + ' million'
        if rest:
            out += ' ' + _en_cardinal(rest)
        return out
    billions, rest = divmod(n, 1_000_000_000)
    out = _en_cardinal(billions) + ' billion'
    if rest:
        out += ' ' + _en_cardinal(rest)
    return out


def _en_ordinal(n: int) -> str:
    cardinal = _en_cardinal(n)
    parts = cardinal.replace('-', ' ').split(' ')
    last = parts[-1]
    if last in _EN_ORDINAL_REPLACE:
        new_last = _EN_ORDINAL_REPLACE[last]
    elif last.endswith('y'):
        new_last = last[:-1] + 'ieth'
    else:
        new_last = last + 'th'
    parts[-1] = new_last
    if '-' in cardinal and len(parts) > 1:
        return parts[0] + '-' + ' '.join(parts[1:])
    return ' '.join(parts)


def _to_cardinal(n: int, language: str) -> str:
    if language == 'en':
        return _en_cardinal(n)
    if _HAS_NUM2WORDS:
        try:
            return _num2words(n, lang=language)
        except (NotImplementedError, Exception):
            return _en_cardinal(n)
    return _en_cardinal(n)


def _to_ordinal(n: int, language: str) -> str:
    if language == 'en':
        return _en_ordinal(n)
    if _HAS_NUM2WORDS:
        try:
            return _num2words(n, lang=language, to='ordinal')
        except (NotImplementedError, Exception):
            return _en_ordinal(n)
    return _en_ordinal(n)


# --- Handlers ---------------------------------------------------------------


def _h_cardinal(text: str, language: str, attrs: dict) -> str:
    cleaned = text.replace(',', '').replace(' ', '').strip()
    if cleaned.startswith(('+', '-')):
        sign = cleaned[0]
        cleaned = cleaned[1:]
    else:
        sign = ''
    if '.' in cleaned:
        whole_str, _, frac = cleaned.partition('.')
        whole = int(whole_str) if whole_str else 0
        whole_words = _to_cardinal(whole, language)
        frac_words = ' '.join(_to_cardinal(int(d), language) for d in frac if d.isdigit())
        out = whole_words + ' point ' + frac_words
    else:
        out = _to_cardinal(int(cleaned), language)
    return ('negative ' if sign == '-' else '') + out


def _h_ordinal(text: str, language: str, attrs: dict) -> str:
    cleaned = re.sub(r'[^\d-]', '', text.strip())
    if not cleaned:
        return text
    return _to_ordinal(int(cleaned), language)


def _h_spell_out(text: str, language: str, attrs: dict) -> str:
    pieces = []
    for ch in text:
        if ch.isspace():
            continue
        if ch.isdigit():
            pieces.append(_to_cardinal(int(ch), language))
        elif ch.isalpha():
            pieces.append(ch.upper())
        else:
            pieces.append(ch)
    return ' '.join(pieces)


_MONTHS_EN = (
    None, 'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December',
)


def _spoken_year_en(year: int) -> str:
    """Speak 1999 as 'nineteen ninety-nine', 2026 as 'twenty twenty-six',
    2007 as 'two thousand seven'."""
    if year < 1000 or year >= 10000:
        return _en_cardinal(year)
    if 2000 <= year <= 2009:
        rest = year - 2000
        if rest == 0:
            return 'two thousand'
        return 'two thousand ' + _en_cardinal(rest)
    upper, lower = divmod(year, 100)
    if lower == 0:
        return _en_cardinal(upper) + ' hundred'
    if lower < 10:
        return _en_cardinal(upper) + ' oh ' + _en_cardinal(lower)
    return _en_cardinal(upper) + ' ' + _en_cardinal(lower)


def _parse_date(text: str, fmt: str) -> Optional[tuple]:
    """Try to parse a date per fmt hint. Return (year, month, day) or None.

    fmt: 'ymd' (2026-04-26), 'mdy' (04/26/2026, default for English),
         'dmy' (26/04/2026), or auto-detect.
    """
    text = text.strip()
    parts = re.split(r'[-/. ]+', text)
    if len(parts) != 3:
        return None
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return None
    a, b, c = nums
    if fmt == 'ymd' or (a > 31 and 1 <= b <= 12 and 1 <= c <= 31):
        return (a, b, c)
    if fmt == 'dmy':
        return (c, b, a)
    if fmt == 'mdy':
        return (c, a, b)
    if a > 12 and b <= 12:
        return (c, b, a)
    return (c, a, b)


def _h_date(text: str, language: str, attrs: dict) -> str:
    fmt = (attrs.get('format') or '').lower()
    if not fmt:
        fmt = 'mdy' if language == 'en' else 'dmy'
    parsed = _parse_date(text, fmt)
    if not parsed:
        return text
    year, month, day = parsed
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return text

    if language == 'en':
        return f'{_MONTHS_EN[month]} {_to_ordinal(day, language)}, {_spoken_year_en(year)}'

    if _HAS_NUM2WORDS:
        try:
            month_word = _num2words(month, lang=language, to='ordinal')
            day_word = _num2words(day, lang=language, to='ordinal')
            year_word = _num2words(year, lang=language)
            return f'{day_word} {month_word} {year_word}'
        except Exception:
            pass
    return text


def _h_time(text: str, language: str, attrs: dict) -> str:
    cleaned = text.strip()
    am_pm = ''
    upper = cleaned.upper()
    if upper.endswith('AM') or upper.endswith('PM'):
        am_pm = upper[-2:]
        cleaned = cleaned[:-2].strip()

    parts = cleaned.split(':')
    if len(parts) not in (2, 3):
        return text
    try:
        hour = int(parts[0])
        minute = int(parts[1])
        second = int(parts[2]) if len(parts) == 3 else 0
    except ValueError:
        return text

    if not am_pm and language == 'en':
        if 0 <= hour <= 11:
            am_pm = 'AM'
        else:
            am_pm = 'PM'
            if hour > 12:
                hour -= 12
        if hour == 0:
            hour = 12

    if language == 'en':
        if minute == 0:
            base = f'{_en_cardinal(hour)} o’clock'
        elif minute < 10:
            base = f'{_en_cardinal(hour)} oh {_en_cardinal(minute)}'
        else:
            base = f'{_en_cardinal(hour)} {_en_cardinal(minute)}'
        if second:
            base += f' and {_en_cardinal(second)} seconds'
        if am_pm:
            base += f' {am_pm}'
        return base

    return text


def _h_telephone(text: str, language: str, attrs: dict) -> str:
    digits = []
    for ch in text:
        if ch.isdigit():
            digits.append(_to_cardinal(int(ch), language))
        elif ch == '+':
            digits.append('plus' if language == 'en' else _to_cardinal(0, language))
    return ' '.join(digits) if digits else text


_CURRENCY_NAMES_EN = {
    'USD': ('dollar', 'cent'),
    'EUR': ('euro', 'cent'),
    'GBP': ('pound', 'penny'),
    'JPY': ('yen', None),
    'CNY': ('yuan', 'fen'),
    'INR': ('rupee', 'paisa'),
    'MXN': ('peso', 'centavo'),
    'CAD': ('Canadian dollar', 'cent'),
    'AUD': ('Australian dollar', 'cent'),
}


def _h_currency(text: str, language: str, attrs: dict) -> str:
    raw = text.strip()
    code = (attrs.get('currency') or '').upper()
    if not code:
        if raw.startswith('$'):
            code = 'USD'
        elif raw.startswith('€'):
            code = 'EUR'
        elif raw.startswith('£'):
            code = 'GBP'
        elif raw.startswith('¥'):
            code = 'JPY'
    body = re.sub(r'[\$€£¥,\s]', '', raw)
    if not body:
        return text
    try:
        if '.' in body:
            whole_str, _, frac_str = body.partition('.')
            whole = int(whole_str) if whole_str else 0
            frac_str = (frac_str + '00')[:2]
            cents = int(frac_str) if frac_str else 0
        else:
            whole = int(body)
            cents = 0
    except ValueError:
        return text

    if language == 'en':
        major, minor = _CURRENCY_NAMES_EN.get(code, ('unit', 'cent'))
        whole_word = _en_cardinal(whole)
        major_word = major + ('s' if whole != 1 else '')
        out = f'{whole_word} {major_word}'
        if cents and minor:
            cents_word = _en_cardinal(cents)
            minor_word = minor + ('s' if cents != 1 else '')
            out += f' and {cents_word} {minor_word}'
        return out
    return text


_HANDLERS: dict[str, Callable[[str, str, dict], str]] = {
    'cardinal': _h_cardinal,
    'number': _h_cardinal,  # alias
    'ordinal': _h_ordinal,
    'spell-out': _h_spell_out,
    'characters': _h_spell_out,
    'date': _h_date,
    'time': _h_time,
    'telephone': _h_telephone,
    'currency': _h_currency,
}
