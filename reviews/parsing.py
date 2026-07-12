"""Pure input parsers for wizard answers. All raise ParseError on bad input."""


class ParseError(Exception):
    """The reply couldn't be understood; .args[0] is a user-facing message."""


# Emoji skin-tone modifiers (U+1F3FB..U+1F3FF) and the variation selector,
# so replies like 👍🏻 match 👍.
_EMOJI_MODIFIERS = {chr(cp) for cp in range(0x1F3FB, 0x1F400)} | {"️"}

_THUMBS_UP = frozenset({"👍", "yes", "y", "true", "up", "like"})
_THUMBS_DOWN = frozenset(
    {"👎", "no", "n", "false", "down", "dislike", "neutral", "meh"}
)


def _normalize(text: str) -> str:
    text = "".join(ch for ch in text if ch not in _EMOJI_MODIFIERS)
    return text.strip().casefold()


_CHECK_YES = frozenset({"✅", "☑", "✔", "yes", "y", "true"})
_CHECK_NO = frozenset({"❌", "✖", "no", "n", "false"})


def parse_check(text: str) -> bool:
    """✅ or ❌ — also accepts yes/no."""
    normalized = _normalize(text)
    if normalized in _CHECK_YES:
        return True
    if normalized in _CHECK_NO:
        return False
    raise ParseError("Please answer with ✅ or ❌ (or yes/no).")


def parse_thumbs(text: str) -> bool:
    """👍 or 👎 — neutral answers count as 👎."""
    normalized = _normalize(text)
    if normalized in _THUMBS_UP:
        return True
    if normalized in _THUMBS_DOWN:
        return False
    raise ParseError("Please answer with 👍 or 👎 (or yes/no).")


_COMMENT_SKIP_WORDS = frozenset({"skip", "none"})


def parse_nonempty(text: str, max_len: int = 200) -> str:
    """A required free-text answer (item/sub-item names)."""
    text = text.strip()
    if not text:
        raise ParseError("Please give a non-empty answer.")
    if len(text) > max_len:
        raise ParseError(f"That's too long — please keep it under {max_len} characters.")
    return text


def parse_comment(text: str, max_len: int = 1000) -> str:
    """Free-text comment; `skip`/`none` leaves it empty."""
    if text.strip().casefold() in _COMMENT_SKIP_WORDS:
        return ""
    return parse_nonempty(text, max_len=max_len)


def parse_int_range(text: str, lo: int, hi: int) -> int:
    text = text.strip()
    try:
        value = int(text)
    except ValueError:
        raise ParseError(f"Please answer with a whole number between {lo} and {hi}.")
    if not lo <= value <= hi:
        raise ParseError(f"That's out of range — please pick a number between {lo} and {hi}.")
    return value
