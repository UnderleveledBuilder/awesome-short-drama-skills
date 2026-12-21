"""Verify the downloadable times against the public article and its translations."""
import codecs
import csv
from decimal import Decimal
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import creator_cutlist as cuts
from lib import ROOT
from locales import Catalog, LANGS


class CutListTests(unittest.TestCase):
    def test_public_measurements(self):
        source = cuts.SOURCE.read_text(encoding="utf-8")
        rows = cuts.rows(source)
        self.assertEqual(len(rows), 11)
        self.assertEqual([r[1] for r in rows], [1, 2, 3, 4, 5, 1, 2, 3, 1, 2, 3])
        self.assertEqual(rows[0][-1], Decimal("0.25"))
        self.assertEqual(rows[2][-1], Decimal("-0.5"))
        self.assertEqual([(clip, i, str(gap)) for clip, i, _, _, gap in rows if abs(gap) > Decimal("0.5")],
                         [("B", 2, "-0.6"), ("C", 1, "-0.9")])
        # A change to the source must reach the export, or fail if it contradicts the article.
        self.assertEqual(cuts.rows(source.replace("2.25、", "2.15、"))[0][-1], Decimal("0.15"))
        for bad in ("", "=2.25、", "2.75、"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cuts.rows(source.replace("2.25、", bad))
        with self.assertRaisesRegex(ValueError, "9/11"):
            cuts.rows(source.replace("3.8、", "3.45、"))  # Changed count, same maximum.
        with self.assertRaisesRegex(ValueError, "切点表"):
            cuts.rows(source + source)

    def test_extract_registers_csv_headings_without_writing(self):
        with tempfile.TemporaryDirectory() as scratch:
            catalog = Catalog(Path(scratch))
            cuts.files(SimpleNamespace(extract=True, catalog=catalog))
            for lang in LANGS.keys() - {"zh"}:
                for header in cuts.HEADERS:
                    self.assertEqual(catalog.missing[lang][header], cuts.PATH)

    def test_localized_files(self):
        catalog = Catalog(ROOT / "web/i18n")
        with tempfile.TemporaryDirectory() as scratch:
            dist = Path(scratch)
            folders = {lang: dist / (spec["prefix"] + cuts.PATH).lstrip("/") for lang, spec in LANGS.items()}
            for folder in folders.values():
                folder.mkdir(parents=True)
            site = SimpleNamespace(extract=False, catalog=catalog, dist=dist)
            cuts.files(site)
            expected = cuts.rows(cuts.SOURCE.read_text(encoding="utf-8"))
            for lang, folder in folders.items():
                payload = (folder / "cut-times.csv").read_bytes()
                self.assertTrue(payload.startswith(codecs.BOM_UTF8))
                headers, *rows = csv.reader(payload.decode("utf-8-sig").splitlines())
                self.assertEqual(headers, [catalog.translate(x, lang, cuts.PATH) for x in cuts.HEADERS])
                for (clip, *numbers), row in zip(expected, rows, strict=True):
                    self.assertEqual(row, [catalog.translate(clip, lang, cuts.PATH), *map(str, numbers)])
                    self.assertEqual(Decimal(row[4]), Decimal(row[3]) - Decimal(row[2]))
            catalog.check()

            catalog.translations["en"].update({"切点序号": " =1+1", "哪一条": '@test, "clip"'})
            catalog.translate.cache_clear()
            cuts.files(site)
            with (folders["en"] / "cut-times.csv").open(encoding="utf-8-sig", newline="") as f:
                headers, first, _, third, *_ = csv.reader(f)
            self.assertEqual(headers[1], "' =1+1")
            self.assertEqual(headers[0], "'" + '@test, "clip"')
            self.assertEqual(first[0], "A")
            self.assertEqual(third[-1], "-0.5")


if __name__ == "__main__":
    unittest.main()
