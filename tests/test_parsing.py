"""Cycles 3-6: pure input parsers. Each raises ParseError on bad input."""

import pytest

from reviews.parsing import ParseError, parse_int_range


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
