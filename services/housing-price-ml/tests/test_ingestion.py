from __future__ import annotations

from pathlib import Path

import pytest

from app.core.constants import FEATURE_COLUMNS, TARGET_COLUMN
from ml.ingest_training_data import read_and_validate_csv

HEADER = ["id", *FEATURE_COLUMNS, TARGET_COLUMN]
VALID_ROW = [1, 1550, 3, 2, 1997, 6800, 4.1, 7.6, 250000]


def write_csv(path: Path, rows: list[list[object]], header: list[str] | None = None) -> Path:
    lines = [",".join(header or HEADER)]
    lines.extend(",".join(str(value) for value in row) for row in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_valid_csv_is_parsed(tmp_path: Path) -> None:
    path = write_csv(tmp_path / "valid.csv", [VALID_ROW, [2, 2000, 4, 2.5, 2010, 8000, 3.0, 8.5, 350000]])
    frame, errors, warnings = read_and_validate_csv(path)
    assert errors == []
    assert warnings == []
    assert len(frame) == 2
    assert list(frame.columns) == HEADER
    assert frame.loc[0, "id"] == 1
    assert frame.loc[1, "bathrooms"] == 2.5


def test_extra_columns_are_allowed(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path / "extra.csv",
        [VALID_ROW + ["ignored"]],
        header=HEADER + ["notes"],
    )
    frame, errors, _ = read_and_validate_csv(path)
    assert errors == []
    assert len(frame) == 1


def test_missing_required_column_fails(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path / "missing.csv",
        [[1, 1550, 3, 2, 1997, 6800, 4.1, 250000]],
        header=["id", *FEATURE_COLUMNS[:-1], TARGET_COLUMN],
    )
    with pytest.raises(ValueError, match="missing required columns"):
        read_and_validate_csv(path)


def test_duplicate_id_fails(tmp_path: Path) -> None:
    path = write_csv(tmp_path / "duplicate.csv", [VALID_ROW, VALID_ROW])
    frame, errors, _ = read_and_validate_csv(path)
    assert frame.empty
    assert any("duplicate id 1" in error for error in errors)


def test_invalid_price_fails(tmp_path: Path) -> None:
    row = list(VALID_ROW)
    row[-1] = 0
    path = write_csv(tmp_path / "bad-price.csv", [row])
    frame, errors, _ = read_and_validate_csv(path)
    assert frame.empty
    assert any("price must be greater than zero" in error for error in errors)


def test_blank_value_fails(tmp_path: Path) -> None:
    row = list(VALID_ROW)
    row[2] = ""
    path = write_csv(tmp_path / "blank.csv", [row])
    frame, errors, _ = read_and_validate_csv(path)
    assert frame.empty
    assert any("bedrooms is missing" in error for error in errors)


def test_too_many_decimal_places_fails(tmp_path: Path) -> None:
    row = list(VALID_ROW)
    row[3] = 2.55
    path = write_csv(tmp_path / "scale.csv", [row])
    frame, errors, _ = read_and_validate_csv(path)
    assert frame.empty
    assert any("more than 1 decimal place" in error for error in errors)


def test_non_integer_square_footage_fails(tmp_path: Path) -> None:
    row = list(VALID_ROW)
    row[1] = 1550.5
    path = write_csv(tmp_path / "integer.csv", [row])
    frame, errors, _ = read_and_validate_csv(path)
    assert frame.empty
    assert any("square_footage=1550.5 must be an integer" in error for error in errors)


def test_fractional_bedrooms_warns_but_is_accepted(tmp_path: Path) -> None:
    row = list(VALID_ROW)
    row[2] = 2.5
    path = write_csv(tmp_path / "fractional-bedrooms.csv", [row])
    frame, errors, warnings = read_and_validate_csv(path)
    assert errors == []
    assert frame.loc[0, "bedrooms"] == 2.5
    assert any("bedrooms=2.5 is not an integer" in warning for warning in warnings)


def test_duplicate_feature_rows_only_warn(tmp_path: Path) -> None:
    second = list(VALID_ROW)
    second[0] = 2
    path = write_csv(tmp_path / "duplicate-features.csv", [VALID_ROW, second])
    frame, errors, warnings = read_and_validate_csv(path)
    assert errors == []
    assert len(frame) == 2
    assert any("duplicate feature/target rows" in warning for warning in warnings)
