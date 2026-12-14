import csv
import tempfile
import unittest
from pathlib import Path

from cereal_images import IMAGE_DIRECTORY, find_product_image


class FindProductImageTests(unittest.TestCase):
    def test_normalizes_case_spacing_and_punctuation(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_directory = Path(temporary_directory)
            image_path = image_directory / "100%Bran.jpg"
            image_path.touch()

            result = find_product_image(" 100% Bran ", image_directory)
            self.assertIsNotNone(result)
            self.assertTrue(result.samefile(image_path))

    def test_matches_the_supplied_muesli_filename_alias(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_directory = Path(temporary_directory)
            image_path = image_directory / "Muesli Raisins, Dates, & Almons.jpg"
            image_path.touch()

            result = find_product_image(
                "Muesli Raisins, Dates, & Almonds",
                image_directory,
            )
            self.assertIsNotNone(result)
            self.assertTrue(result.samefile(image_path))

    def test_returns_none_when_a_product_has_no_image(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_directory = Path(temporary_directory)
            (image_directory / "Other Cereal.jpg").touch()

            self.assertIsNone(find_product_image("Missing Cereal", image_directory))

    def test_detects_an_image_added_after_an_earlier_lookup(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_directory = Path(temporary_directory)
            self.assertIsNone(find_product_image("New Cereal", image_directory))

            image_path = image_directory / "New Cereal.jpg"
            image_path.touch()

            result = find_product_image("New Cereal", image_directory)
            self.assertIsNotNone(result)
            self.assertTrue(result.samefile(image_path))

    def test_every_supplied_cereal_has_a_matching_image(self):
        project_root = Path(__file__).resolve().parents[1]
        csv_path = project_root / "cereal.csv"
        with csv_path.open(newline="", encoding="utf-8-sig") as source:
            rows = list(csv.DictReader(source, delimiter=";"))

        if rows and rows[0].get("name", "").strip().casefold() == "string":
            rows = rows[1:]

        unmatched = [
            row["name"]
            for row in rows
            if find_product_image(row["name"]) is None
        ]

        self.assertEqual(len(rows), 77)
        self.assertEqual(unmatched, [])
        self.assertTrue(IMAGE_DIRECTORY.is_dir())


if __name__ == "__main__":
    unittest.main()
