from types import SimpleNamespace

import pytest

from app.applicability import applies_to, parse_ranges, serial_number


def _sb(family: str, ranges: str) -> SimpleNamespace:
    return SimpleNamespace(family=family, applicability_ranges=ranges)


def _engine(serial: str, family: str) -> SimpleNamespace:
    return SimpleNamespace(serial=serial, family=family)


def test_parse_ranges_reads_disjoint_inclusive_pairs():
    assert parse_ranges("000500-000900,001200-001300") == [(500, 900), (1200, 1300)]


def test_parse_ranges_tolerates_whitespace_and_empty_parts():
    assert parse_ranges(" 001000-001500 , ") == [(1000, 1500)]


def test_parse_ranges_rejects_malformed_pairs():
    with pytest.raises(ValueError):
        parse_ranges("001000")


def test_serial_number_uses_digits_after_last_dash():
    assert serial_number("TF9-001234") == 1234
    assert serial_number("TF7X-000100") == 100


@pytest.mark.parametrize("serial", ["TF9-000500", "TF9-000900", "TF9-001200", "TF9-001300"])
def test_range_boundaries_are_inclusive(serial):
    assert applies_to(_sb("TF-9", "000500-000900,001200-001300"), _engine(serial, "TF-9"))


@pytest.mark.parametrize("serial", ["TF9-000499", "TF9-000901", "TF9-001199", "TF9-001301"])
def test_serials_just_outside_ranges_do_not_apply(serial):
    assert not applies_to(_sb("TF-9", "000500-000900,001200-001300"), _engine(serial, "TF-9"))


def test_wrong_family_does_not_apply_even_inside_range():
    assert not applies_to(_sb("TF-9", "001000-001500"), _engine("TF7X-001234", "TF-7X"))
