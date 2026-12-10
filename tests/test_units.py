#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for unit normalization that keeps the source.

Claims under test:

* `normalize_quantity(250, "cm")` yields 2.5 m and keeps `source_value=250`
  and `source_unit="cm"` — normalization never replaces what the source said;
* the experiment observation path stores the normalized pair *and* the source
  pair, so a reviewer can check the conversion;
* an unknown unit is not converted: status `needs_review`, no normalized value,
  the source number is untouched, and analysis excludes the record with a
  stated count;
* a hand-edited observation whose normalized value disagrees with its source is
  refused (`EXPERIMENT_INVALID`) instead of trusted;
* case is not silently folded: `CM` is unknown, not a metre.

Run:
    python3 tests/test_units.py
    python3 -m pytest tests/test_units.py -q
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):  # pragma: no cover
        pass

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from botai_core import experiments as X, units  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "units"

_passed = 0
_failures: list[str] = []


def check(name, condition, detail=""):
    global _passed
    if condition:
        _passed += 1
        print(f"  ok   {name}")
    else:
        _failures.append(name)
        print(f"  FAIL {name}  {detail}")


def expect_unit_error(name, fn, code):
    try:
        fn()
    except units.UnitError as e:
        check(name, e.code == code, f"код {e.code}, ожидался {code}")
    except Exception as e:  # noqa: BLE001
        check(name, False, f"неожиданное исключение: {type(e).__name__}: {e}")
    else:
        check(name, False, "ошибка не возникла")


def expect_experiment_error(name, fn, code):
    try:
        fn()
    except X.ExperimentError as e:
        check(name, e.code == code, f"код {e.code}, ожидался {code}")
    except Exception as e:  # noqa: BLE001
        check(name, False, f"неожиданное исключение: {type(e).__name__}: {e}")
    else:
        check(name, False, "ошибка не возникла")


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def experiment_document(observations=None):
    return {
        "schema_version": 2,
        "experiment_id": "exp-units",
        "name": "Единицы измерения",
        "hypothesis": "Нормализация не меняет выводы",
        "variants": ["style-visual", "style-verbal"],
        "metrics": ["distance_to_target"],
        "observations": list(observations or []),
    }


def add_arm(document, variant, prefix, values, unit):
    for index, value in enumerate(values):
        document = X.record_observation(
            document,
            unit_id="%s-%d" % (prefix, index),
            variant=variant,
            metric="distance_to_target",
            value=value,
            unit=unit,
        )
    return document


def test_normalizer_keeps_the_source():
    fixture = load_fixture("measurement_cm.json")
    result = units.normalize_quantity(fixture["value"], fixture["unit"])

    check(
        "250 cm нормализуется в 2.5 m",
        result["value"] == 2.5 and result["unit"] == "m",
        str(result),
    )
    check(
        "исходное число сохранено",
        result["source_value"] == 250,
        str(result["source_value"]),
    )
    check(
        "исходная единица сохранена",
        result["source_unit"] == "cm",
        str(result["source_unit"]),
    )
    check(
        "статус normalized",
        result["status"] == units.NORMALIZED,
        str(result["status"]),
    )
    check(
        "преобразование названо",
        result["conversion"] == {"from": "cm", "to": "m", "factor": 0.01},
        str(result["conversion"]),
    )


def test_observation_path_keeps_both_pairs():
    fixture = load_fixture("measurement_cm.json")
    updated = X.record_observation(
        experiment_document(),
        unit_id="u-source",
        variant="style-visual",
        metric="distance_to_target",
        value=fixture["value"],
        unit=fixture["unit"],
    )
    observation = updated["observations"][-1]

    check(
        "в записи нормализованное значение",
        observation["value"] == 2.5,
        str(observation),
    )
    check(
        "в записи нормализованная единица",
        observation["unit"] == "m",
        str(observation.get("unit")),
    )
    check(
        "в записи исходное число",
        observation["source_value"] == 250,
        str(observation.get("source_value")),
    )
    check(
        "в записи исходная единица",
        observation["source_unit"] == "cm",
        str(observation.get("source_unit")),
    )
    check(
        "в записи статус",
        observation["normalization_status"] == units.NORMALIZED,
        str(observation.get("normalization_status")),
    )
    # The pair must survive a JSON round trip, or it is not available to a
    # reviewer who opens the file later.
    reloaded = X.validate_experiment(json.loads(json.dumps(updated)))
    check(
        "запись переживает JSON-перезапись",
        reloaded["observations"][-1]["source_unit"] == "cm",
        str(reloaded["observations"][-1]),
    )


def test_unknown_unit_requires_review():
    fixture = load_fixture("measurement_unknown_unit.json")
    result = units.normalize_quantity(fixture["value"], fixture["unit"])

    check(
        "неизвестная единица получает needs_review",
        result["status"] == units.NEEDS_REVIEW,
        str(result["status"]),
    )
    check(
        "нормализованного значения нет",
        result["value"] is None and result["unit"] is None,
        str(result),
    )
    check(
        "исходное число не тронуто",
        result["source_value"] == 12,
        str(result["source_value"]),
    )
    check(
        "исходная единица не тронута",
        result["source_unit"] == "furlong",
        str(result["source_unit"]),
    )
    check(
        "преобразование не выдумано",
        result["conversion"] is None,
        str(result["conversion"]),
    )
    check(
        "причина названа",
        "не распознана" in result["reason_ru"],
        result["reason_ru"],
    )


def test_unknown_unit_is_excluded_from_analysis():
    document = experiment_document()
    document = add_arm(document, "style-visual", "u-a", [100, 110, 120, 130, 140], "cm")
    document = add_arm(document, "style-verbal", "u-b", [200, 210, 220, 230, 240], "cm")
    document = X.record_observation(
        document,
        unit_id="u-unknown",
        variant="style-visual",
        metric="distance_to_target",
        value=12,
        unit="furlong",
    )

    flagged = document["observations"][-1]
    check(
        "неизвестная единица в записи помечена",
        flagged["normalization_status"] == units.NEEDS_REVIEW,
        str(flagged),
    )
    check(
        "число осталось исходным, а не преобразованным",
        flagged["value"] == 12.0 and flagged["unit"] is None,
        str(flagged),
    )

    report = X.analyze(document, min_n=5, imbalance_tolerance=0.30)
    check(
        "запись исключена из знаменателя",
        report["denominator"] == 10,
        str(report["denominator"]),
    )
    check(
        "счётчик требующих проверки назван",
        report["needs_review"] == 1,
        str(report.get("needs_review")),
    )
    check(
        "причина исключения названа",
        "требуют проверки" in report["denominator_ru"],
        report["denominator_ru"],
    )
    means = report["metrics"]["distance_to_target"]["variants"]
    check(
        "средние считаются по нормализованным значениям",
        means["style-visual"]["mean"] == 1.2 and means["style-verbal"]["mean"] == 2.2,
        str(means),
    )


def test_tampered_conversion_is_refused():
    observation = {
        "unit_id": "u-tampered",
        "variant": "style-visual",
        "metric": "distance_to_target",
        "value": 2.0,
        "unit": "m",
        "source_value": 250,
        "source_unit": "cm",
        "normalization_status": units.NORMALIZED,
    }
    expect_experiment_error(
        "подмена нормализованного значения отклонена",
        lambda: X.validate_experiment(experiment_document([observation])),
        "EXPERIMENT_INVALID",
    )


def test_case_is_not_silently_folded():
    result = units.normalize_quantity(1, "CM")
    check(
        "CM не превращается молча в cm",
        result["status"] == units.NEEDS_REVIEW and result["value"] is None,
        str(result),
    )


def test_blank_unit_is_review_not_a_guess():
    result = units.normalize_quantity(5, None)
    check(
        "без единицы значение требует проверки",
        result["status"] == units.NEEDS_REVIEW,
        str(result["status"]),
    )
    check(
        "без единицы исходное число сохранено",
        result["source_value"] == 5 and result["source_unit"] is None,
        str(result),
    )


def test_non_numeric_value_is_an_error():
    expect_unit_error(
        "строковое значение не считается числом",
        lambda: units.normalize_quantity("250", "cm"),
        "VALUE_NOT_NUMERIC",
    )
    expect_unit_error(
        "бесконечность не считается измерением",
        lambda: units.normalize_quantity(float("inf"), "cm"),
        "VALUE_NOT_FINITE",
    )


def main():
    for test in (
        test_normalizer_keeps_the_source,
        test_observation_path_keeps_both_pairs,
        test_unknown_unit_requires_review,
        test_unknown_unit_is_excluded_from_analysis,
        test_tampered_conversion_is_refused,
        test_case_is_not_silently_folded,
        test_blank_unit_is_review_not_a_guess,
        test_non_numeric_value_is_an_error,
    ):
        print("== %s ==" % test.__name__)
        test()

    print()
    if _failures:
        print("%d passed, %d failed" % (_passed, len(_failures)))
        for name in _failures:
            print("  FAIL %s" % name)
        return 1
    print("%d passed, 0 failed" % _passed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
