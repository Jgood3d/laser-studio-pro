"""Publipostage : lecture d'une liste de prénoms dans un CSV."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
from laser_studio.vector import csv_names as cn  # noqa: E402


def names(text, **kw):
    rows = cn.parse_table(text)
    header = kw.pop("has_header", cn.looks_like_header(rows))
    column = kw.pop("column", cn.default_column(rows, header))
    return cn.extract_names(rows, column, header, **kw)[0]


class CsvNamesTests(unittest.TestCase):
    def test_one_name_per_line(self):
        self.assertEqual(names("Léa\nTom\nAnna\n"), ["Léa", "Tom", "Anna"])

    def test_header_is_skipped_and_column_found(self):
        text = "Nom;Prénom;Ville\nDupont;Léa;Reims\nMartin;Tom;Metz\n"
        self.assertEqual(names(text), ["Léa", "Tom"])

    def test_commas_tabs_and_pipes(self):
        self.assertEqual(names("name,age\nEmma,4\nNoé,6\n"), ["Emma", "Noé"])
        self.assertEqual(names("Prénom\tClasse\nZoé\tCE1\n"), ["Zoé"])
        self.assertEqual(names("first name|x\nLiam|1\n"), ["Liam"])

    def test_quoted_cells_and_inner_delimiter(self):
        self.assertEqual(names('Prénom;Note\n"Jean-Pierre";"a;b"\n'), ["Jean-Pierre"])

    def test_no_header_keeps_the_first_row(self):
        self.assertEqual(names("Léa;12\nTom;9\n"), ["Léa", "Tom"])

    def test_bom_and_windows_1252(self):
        self.assertEqual(names(cn.decode_bytes("\ufeffPrénom\nÉloïse\n".encode("utf-8"))), ["Éloïse"])
        self.assertEqual(names(cn.decode_bytes("Prénom\nÉloïse\nRenée\n".encode("cp1252"))), ["Éloïse", "Renée"])

    def test_empty_cells_and_blank_lines_are_ignored(self):
        self.assertEqual(names("Prénom;x\nLéa;1\n\n;2\nTom;3\n"), ["Léa", "Tom"])

    def test_spaces_and_invisible_characters_are_cleaned(self):
        self.assertEqual(names("Prénom\n  Anne   Sophie \u200b\nTom\u00a0\n"), ["Anne Sophie", "Tom"])

    def test_duplicates_ignoring_case_and_accents(self):
        rows = cn.parse_table("Léa\nlea\nLÉA\nTom\n")
        got, dropped, dup = cn.extract_names(rows, unique=True)
        self.assertEqual((got, dropped, dup), (["Léa", "Tom"], 0, 2))
        self.assertEqual(len(cn.extract_names(rows, unique=False)[0]), 4)

    def test_limit(self):
        rows = [[f"n{i}"] for i in range(10)]
        got, dropped, _ = cn.extract_names(rows, limit=4)
        self.assertEqual((len(got), dropped), (4, 6))

    def test_missing_column_gives_nothing(self):
        self.assertEqual(cn.extract_names([["a"], ["b"]], column=3)[0], [])

    def test_labels_and_default_column(self):
        rows = cn.parse_table("Nom;Prénom\nA;B\n")
        self.assertEqual(cn.column_labels(rows, True), ["Nom", "Prénom"])
        self.assertEqual(cn.default_column(rows, True), 1)
        self.assertEqual(cn.column_labels(rows, False), ["1", "2"])

    def test_empty_file(self):
        self.assertEqual(cn.parse_table(""), [])
        self.assertEqual(cn.parse_table("\n\n"), [])

    def test_read_names_file(self):
        import tempfile
        with tempfile.NamedTemporaryFile("wb", suffix=".csv", delete=False) as f:
            f.write("Prénom;Ville\nLéa;Reims\nLéa;Metz\nTom;Nancy\n".encode("utf-8"))
        try:
            self.assertEqual(cn.read_names_file(f.name, unique=True)[0], ["Léa", "Tom"])
        finally:
            os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
