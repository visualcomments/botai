# -*- coding: utf-8 -*-
"""Normalize a measured value without erasing what the source said.

Why this module exists
----------------------
A normalized number on its own cannot be reviewed. "1.5 m" does not show that
the source wrote "150 cm", cannot reveal a conversion error, and cannot be
checked by a teacher who only has the normalized record. This module therefore
returns the normalized value *and* the exact source value and unit in one
record, and it never overwrites the source with the result.

Two rules, both enforced by the shape of the return value:

* **The source is kept verbatim.** `source_value` and `source_unit` are the
  caller's values, not the converted ones. Formatting differences (a stripped
  unit, for example) do not change the recorded source.
* **An unknown unit is not guessed.** No conversion factor is applied, the
  normalized value is `None`, and the record carries `status =
  "needs_review"` with a reason. A caller that only looks at `value` cannot
  mistake an unconverted number for a normalized one.

Scope, stated honestly: this is a deliberately small table, currently one
pair — `cm` to `m`. Adding a unit is a data change in `_UNIT_TABLE`, not a new
code path. Units are matched case-sensitively (`CM` is unknown, not silently
lowercased to `cm`), because SI prefixes are case-sensitive and a silent
case-fold can turn a millimetre into a metre.
"""

from __future__ import annotations

import math

NORMALIZED = "normalized"
NEEDS_REVIEW = "needs_review"

STATUS_RU = {
    NORMALIZED: "нормализовано",
    NEEDS_REVIEW: "требует проверки",
}

# Only the pair this slice needs. Each entry is (factor to the base unit,
# canonical base unit). Russian abbreviations are included because the course
# language is Russian; the source spelling is still preserved in source_unit.
_UNIT_TABLE = {
    "cm": (0.01, "m"),
    "см": (0.01, "m"),
    "m": (1.0, "m"),
    "м": (1.0, "m"),
}


class UnitError(RuntimeError):
    """A value that cannot be treated as a quantity, with a stable code."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def _number(value):
    """Return `value` if it is a finite number; otherwise raise."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise UnitError(
            "VALUE_NOT_NUMERIC",
            "значение должно быть числом, получено %r" % (value,),
        )
    try:
        as_float = float(value)
    except (OverflowError, ValueError):
        raise UnitError(
            "VALUE_NOT_FINITE",
            "значение не помещается в число с плавающей точкой: %r" % (value,),
        )
    if not math.isfinite(as_float):
        raise UnitError(
            "VALUE_NOT_FINITE",
            "значение должно быть конечным числом, получено %r" % (value,),
        )
    return value


def _review_record(source_value, source_unit, reason_ru):
    """A record that refuses to invent a normalized value."""
    return {
        "status": NEEDS_REVIEW,
        "status_ru": STATUS_RU[NEEDS_REVIEW],
        "value": None,
        "unit": None,
        "source_value": source_value,
        "source_unit": source_unit,
        "conversion": None,
        "reason_ru": reason_ru,
    }


def normalize_quantity(value, unit):
    """Normalize `value` from `unit` to the base unit, keeping the source.

    The returned dict always contains:

    * `status` — `normalized` or `needs_review`;
    * `value` and `unit` — the normalized pair, or `None` when no conversion
      was made;
    * `source_value` and `source_unit` — exactly what the caller supplied;
    * `conversion` — `{"from", "to", "factor"}` for a conversion, else `None`;
    * `reason_ru` — a human-readable explanation for review.

    A blank or non-string unit is review-needed rather than an error: the
    caller still has a value, and the honest answer is that its unit could not
    be established. A non-numeric or non-finite value *is* an error, because
    there is no quantity to review at all.
    """
    source_value = _number(value)
    source_unit = unit

    if not isinstance(unit, str) or not unit.strip():
        return _review_record(
            source_value,
            source_unit,
            "единица не указана: значение %r не преобразовано и требует "
            "проверки человеком" % (source_value,),
        )

    lookup = unit.strip()
    entry = _UNIT_TABLE.get(lookup)
    if entry is None:
        return _review_record(
            source_value,
            source_unit,
            "единица «%s» не распознана: значение %r не преобразовано и "
            "требует проверки человеком" % (lookup, source_value),
        )

    factor, base_unit = entry
    # Round only the displayed normalized value; `source_value` stays exact,
    # so a reviewer can recompute. Twelve decimals is far below the precision
    # of the units in the table and keeps the JSON output deterministic.
    normalized = round(float(source_value) * factor, 12)
    return {
        "status": NORMALIZED,
        "status_ru": STATUS_RU[NORMALIZED],
        "value": normalized,
        "unit": base_unit,
        "source_value": source_value,
        "source_unit": source_unit,
        "conversion": {"from": lookup, "to": base_unit, "factor": factor},
        "reason_ru": "%r %s -> %r %s (коэффициент %s)"
        % (source_value, lookup, normalized, base_unit, factor),
    }


def is_known_unit(unit):
    """True only for a unit the table can normalize without review."""
    if not isinstance(unit, str):
        return False
    return unit.strip() in _UNIT_TABLE


__all__ = [
    "NORMALIZED",
    "NEEDS_REVIEW",
    "STATUS_RU",
    "UnitError",
    "normalize_quantity",
    "is_known_unit",
]
