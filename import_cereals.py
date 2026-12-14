import argparse
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


CSV_TO_DATABASE_COLUMNS = {
    "name": "name",
    "mfr": "mfr",
    "type": "type",
    "calories": "calories",
    "protein": "protein",
    "fat": "fat",
    "sodium": "sodium",
    "fiber": "fiber",
    "carbo": "carbo",
    "sugars": "sugars",
    "potass": "potassium",
    "vitamins": "vitamins",
    "shelf": "shelf",
    "weight": "weight",
    "cups": "cups",
    "rating": "rating",
}

INTEGER_COLUMNS = {
    "calories",
    "protein",
    "fat",
    "sodium",
    "sugars",
    "potassium",
    "vitamins",
    "shelf",
}

TEXT_COLUMNS = {"name", "mfr", "type"}
METADATA_VALUES = {"string", "categorical", "int", "float"}
DEFAULT_CSV_PATH = Path(__file__).with_name("cereal.csv")


def _is_metadata_row(row: list[str]) -> bool:
    return bool(row) and all(
        value.strip().casefold() in METADATA_VALUES for value in row
    )


def _parse_value(
    csv_column: str,
    database_column: str,
    raw_value: str,
    source: Path,
    line_number: int,
) -> Any:
    value = raw_value.strip()
    location = f"{source}:{line_number}: column '{csv_column}'"

    if database_column in TEXT_COLUMNS:
        if not value:
            raise ValueError(f"{location} cannot be empty.")
        if database_column == "name" and len(value) > 100:
            raise ValueError(f"{location} cannot exceed 100 characters.")
        if database_column == "mfr":
            if len(value) != 1:
                raise ValueError(f"{location} must be a one-character code.")
            return value.upper()
        if database_column == "type":
            normalized_type = value.upper()
            if normalized_type not in {"C", "H"}:
                raise ValueError(f"{location} must be C or H.")
            return normalized_type
        return value

    if not value or value == "-1":
        return None

    if database_column in INTEGER_COLUMNS:
        try:
            return int(value)
        except ValueError as error:
            raise ValueError(f"{location} must contain an integer.") from error

    try:
        decimal_value = Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"{location} must contain a number.") from error

    if not decimal_value.is_finite():
        raise ValueError(f"{location} must contain a finite number.")
    return None if decimal_value == -1 else decimal_value


def parse_cereal_csv(csv_path: str | Path) -> list[dict[str, Any]]:
    source = Path(csv_path)
    records: list[dict[str, Any]] = []
    seen_names: set[str] = set()

    with source.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.reader(csv_file, delimiter=";")
        try:
            header = [column.strip().casefold() for column in next(reader)]
        except StopIteration as error:
            raise ValueError(f"{source} is empty.") from error

        if len(header) != len(set(header)):
            raise ValueError(f"{source} contains duplicate column names.")

        expected_columns = set(CSV_TO_DATABASE_COLUMNS)
        if set(header) != expected_columns:
            missing = sorted(expected_columns - set(header))
            unexpected = sorted(set(header) - expected_columns)
            raise ValueError(
                f"{source} has an unexpected header. "
                f"Missing columns: {missing}; unexpected columns: {unexpected}."
            )

        for row in reader:
            line_number = reader.line_num
            if not row or not any(value.strip() for value in row):
                continue
            if _is_metadata_row(row):
                continue
            if len(row) != len(header):
                raise ValueError(
                    f"{source}:{line_number} has {len(row)} values; "
                    f"expected {len(header)}."
                )

            csv_values = dict(zip(header, row))
            record = {
                database_column: _parse_value(
                    csv_column,
                    database_column,
                    csv_values[csv_column],
                    source,
                    line_number,
                )
                for csv_column, database_column in CSV_TO_DATABASE_COLUMNS.items()
            }

            name = record["name"]
            if name in seen_names:
                raise ValueError(
                    f"{source}:{line_number} contains duplicate cereal name "
                    f"'{name}'."
                )
            seen_names.add(name)
            records.append(record)

    if not records:
        raise ValueError(f"{source} contains no cereal data rows.")
    return records


def import_cereals(records: list[dict[str, Any]]) -> None:
    from main import connect_to_database

    database_columns = tuple(CSV_TO_DATABASE_COLUMNS.values())
    column_list = ", ".join(database_columns)
    placeholders = ", ".join("%s" for _ in database_columns)
    update_columns = (column for column in database_columns if column != "name")
    assignments = ", ".join(
        f"{column} = EXCLUDED.{column}" for column in update_columns
    )
    query = (
        f"INSERT INTO cereal ({column_list}) VALUES ({placeholders}) "
        f"ON CONFLICT (name) DO UPDATE SET {assignments}"
    )
    values = [
        tuple(record[column] for column in database_columns) for record in records
    ]

    with connect_to_database() as connection:
        with connection.cursor() as cursor:
            cursor.executemany(query, values)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate a cereal CSV and optionally import it into PostgreSQL."
    )
    parser.add_argument(
        "csv_path",
        nargs="?",
        type=Path,
        default=DEFAULT_CSV_PATH,
        help="CSV file to parse (defaults to cereal.csv in the project folder).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Insert new cereals and update matching names in the database.",
    )
    args = parser.parse_args()

    records = parse_cereal_csv(args.csv_path)
    if not args.apply:
        print(
            f"Validated {len(records)} cereal rows from {args.csv_path}; "
            "database unchanged. Use --apply to import."
        )
        return

    import_cereals(records)
    print(f"Imported or updated {len(records)} cereal rows from {args.csv_path}.")


if __name__ == "__main__":
    main()
