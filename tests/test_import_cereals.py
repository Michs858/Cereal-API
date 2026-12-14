import tempfile
import unittest
from pathlib import Path

from import_cereals import parse_cereal_csv


HEADER = (
    "name;mfr;type;calories;protein;fat;sodium;fiber;carbo;sugars;"
    "potass;vitamins;shelf;weight;cups;rating"
)
METADATA = (
    "String;Categorical;Categorical;Int;Int;Int;Int;Float;Float;Int;"
    "Int;Int;Int;Float;Float;Float"
)


class ParseCerealCsvTests(unittest.TestCase):
    def write_csv(self, contents: str) -> Path:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        path = Path(temporary_directory.name) / "cereals.csv"
        path.write_text(contents, encoding="utf-8")
        return path

    def test_skips_metadata_row_maps_potassium_and_normalizes_missing_values(self):
        path = self.write_csv(
            f"{HEADER}\n"
            f"{METADATA}\n"
            "Bran Cereal;N;C;70;4;1;130;10;-1;6;280;25;3;1;0.33;68.4\n"
            "Plain Cereal;Q;C;80;3;1;100;2;8;-1;-1;0;2;1;0.5;45.2\n"
        )

        records = parse_cereal_csv(path)

        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["potassium"], 280)
        self.assertIsNone(records[0]["carbo"])
        self.assertIsNone(records[1]["sugars"])
        self.assertIsNone(records[1]["potassium"])

    def test_rejects_rows_with_the_wrong_number_of_values(self):
        path = self.write_csv(f"{HEADER}\nBran Cereal;N;C;70\n")

        with self.assertRaisesRegex(ValueError, "expected 16"):
            parse_cereal_csv(path)

    def test_rejects_duplicate_names_before_import(self):
        row = "Bran Cereal;N;C;70;4;1;130;10;5;6;280;25;3;1;0.33;68.4"
        path = self.write_csv(f"{HEADER}\n{row}\n{row}\n")

        with self.assertRaisesRegex(ValueError, "duplicate cereal name"):
            parse_cereal_csv(path)

    def test_rejects_names_longer_than_the_database_column(self):
        long_name = "C" * 101
        row = f"{long_name};N;C;70;4;1;130;10;5;6;280;25;3;1;0.33;68.4"
        path = self.write_csv(f"{HEADER}\n{row}\n")

        with self.assertRaisesRegex(ValueError, "cannot exceed 100 characters"):
            parse_cereal_csv(path)


if __name__ == "__main__":
    unittest.main()
