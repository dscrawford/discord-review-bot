"""Cycles 3-6: pure input parsers. Each raises ParseError on bad input."""

import pytest

from reviews.parsing import (
    ParseError,
    parse_check,
    parse_comment,
    parse_int_range,
    parse_nonempty,
    parse_thumbs,
)


class TestParseIntRange:
    def test_valid(self):
        assert parse_int_range("7", 0, 10) == 7

    def test_bounds_inclusive(self):
        assert parse_int_range("0", 0, 10) == 0
        assert parse_int_range("10", 0, 10) == 10
        assert parse_int_range("5", 0, 5) == 5

    def test_whitespace_stripped(self):
        assert parse_int_range("  3 ", 0, 5) == 3

    def test_out_of_range(self):
        with pytest.raises(ParseError):
            parse_int_range("11", 0, 10)
        with pytest.raises(ParseError):
            parse_int_range("-1", 0, 10)

    def test_not_an_int(self):
        with pytest.raises(ParseError):
            parse_int_range("seven", 0, 10)
        with pytest.raises(ParseError):
            parse_int_range("7.5", 0, 10)
        with pytest.raises(ParseError):
            parse_int_range("", 0, 10)


class TestParseThumbs:
    @pytest.mark.parametrize("text", ["👍", "👍🏻", "yes", "Y", "  like ", "up", "true"])
    def test_positive(self, text):
        assert parse_thumbs(text) is True

    @pytest.mark.parametrize("text", ["👎", "👎🏻", "no", "N", "down", "false", "dislike"])
    def test_negative(self, text):
        assert parse_thumbs(text) is False

    @pytest.mark.parametrize("text", ["neutral", "meh", "Neutral"])
    def test_neutral_counts_as_negative(self, text):
        assert parse_thumbs(text) is False

    def test_garbage_raises(self):
        with pytest.raises(ParseError):
            parse_thumbs("banana")
        with pytest.raises(ParseError):
            parse_thumbs("")


class TestParseCheck:
    @pytest.mark.parametrize("text", ["✅", "☑️", "✔️", "yes", "Y", " true "])
    def test_positive(self, text):
        assert parse_check(text) is True

    @pytest.mark.parametrize("text", ["❌", "✖️", "no", "N", "false"])
    def test_negative(self, text):
        assert parse_check(text) is False

    def test_garbage_raises(self):
        with pytest.raises(ParseError):
            parse_check("maybe")
        with pytest.raises(ParseError):
            parse_check("")


class TestRangeConstants:
    def test_shared_ranges(self):
        from reviews.parsing import QUALITY_RANGE, SCALE_RANGE

        assert QUALITY_RANGE == (0, 10)
        assert SCALE_RANGE == (0, 5)


class TestParseNonempty:
    def test_returns_stripped_text(self):
        assert parse_nonempty("  Severance ") == "Severance"

    def test_control_characters_removed(self):
        # \x1f is the item-key separator; it must never survive parsing
        assert parse_nonempty("A\x1fB") == "AB"
        assert parse_nonempty("A\x00\x08B") == "AB"

    def test_only_control_characters_is_empty(self):
        with pytest.raises(ParseError):
            parse_nonempty("\x1f\x00")

    def test_empty_raises(self):
        with pytest.raises(ParseError):
            parse_nonempty("   ")

    def test_too_long_raises(self):
        with pytest.raises(ParseError):
            parse_nonempty("x" * 201)
        assert parse_nonempty("x" * 200) == "x" * 200


class TestParseComment:
    def test_returns_stripped_text(self):
        assert parse_comment(" Great show. ") == "Great show."

    @pytest.mark.parametrize("text", ["skip", "SKIP", "none", " skip "])
    def test_skip_words_give_empty(self, text):
        assert parse_comment(text) == ""

    def test_empty_raises(self):
        with pytest.raises(ParseError):
            parse_comment("   ")

    def test_too_long_raises(self):
        with pytest.raises(ParseError):
            parse_comment("x" * 1001)
        assert parse_comment("x" * 1000) == "x" * 1000
