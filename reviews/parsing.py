"""Pure input parsers for wizard answers. All raise ParseError on bad input."""


class ParseError(Exception):
    """The reply couldn't be understood; .args[0] is a user-facing message."""


def parse_int_range(text: str, lo: int, hi: int) -> int:
    text = text.strip()
    try:
        value = int(text)
    except ValueError:
        raise ParseError(f"Please answer with a whole number between {lo} and {hi}.")
    if not lo <= value <= hi:
        raise ParseError(f"That's out of range — please pick a number between {lo} and {hi}.")
    return value
