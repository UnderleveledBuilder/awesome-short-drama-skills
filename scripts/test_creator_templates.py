"""Template downloads should be useful before a single browser script runs."""
import csv
from html import unescape
from pathlib import Path
import re
import tempfile
from types import SimpleNamespace
import unittest

import creator_templates as kit
from locales import Body, CJK, LANGS


class TemplateTests(unittest.TestCase):
    def test_episode_timing(self):
        windows = list(kit.rows())
        self.assertEqual(len(windows), 2)
        self.assertIn("心灵捕手", kit.EPISODE)
        self.assertIn(kit.ACADEMY, kit.EPISODE)
        self.assertIn("oscars.org/", kit.ACADEMY)
        self.assertIn("BV1bKnw6zEsV", kit.FILM)
        self.assertEqual([row[2:5] for row in windows],
                         [("01:58", "02:28", "30"), ("04:25", "04:43", "18")])
        total = 0
        for index, (number, scene, start, end, seconds, *directions) in enumerate(windows, 1):
            self.assertEqual(number, str(index))
            self.assertTrue(scene.strip())
            self.assertGreater(int(seconds), 0)
            self.assertEqual(int(start[:2]) * 60 + int(start[3:]) + int(seconds),
                             int(end[:2]) * 60 + int(end[3:]))
            self.assertTrue(all(directions))
            total += int(seconds)
        self.assertEqual(total, 48)

    def test_locale_files_match_visible_text(self):
        pages = {}

        def register(lang, path, **fields):
            pages[(lang, path)] = fields["body"]

        def translate(text, lang, path):
            self.assertEqual(path, kit.PATH)
            return f'{lang} "{text}",' if lang != "zh" and CJK.search(text) else text

        with tempfile.TemporaryDirectory() as scratch:
            site = SimpleNamespace(extract=False, dist=Path(scratch), page=register,
                                   h1=lambda lang, title: f"<h1>{title}</h1>",
                                   catalog=SimpleNamespace(translate=translate))
            kit.pages(site)
            self.assertEqual(list(pages), [("zh", kit.PATH)])
            source = Body(pages["zh", kit.PATH], kit.PATH)
            for lang, spec in LANGS.items():
                folder = site.dist / (spec["prefix"] + kit.PATH).lstrip("/")
                folder.mkdir(parents=True)
                body = source.render(lambda line: translate(line, lang, kit.PATH), lang,
                                     "https://shortdramaskills.com", "https://write.shortdramaskills.com/")
                (folder / "index.html").write_text(body, encoding="utf-8")
            kit.files(site)
            for lang, spec in LANGS.items():
                folder = site.dist / (spec["prefix"] + kit.PATH).lstrip("/")
                body = (folder / "index.html").read_text(encoding="utf-8")
                self.assertIn(f'href="{spec["prefix"]}/tools/shot-duration/?example=episode"', body)
                links = set(re.findall(r'href="([^"]+)" download', body))
                self.assertEqual(links, {"script-template.txt", "episode-01.txt", "shot-list.csv", "shot-template.csv"})
                for element, name in [("episode", "episode-01.txt"), ("blank", "script-template.txt")]:
                    visible = unescape(re.search(f'<pre id="{element}-text">(.*?)</pre>', body, re.S)[1])
                    self.assertEqual((folder / name).read_text(encoding="utf-8"), visible + "\n")
                for name in ("shot-list.csv", "shot-template.csv"):
                    with (folder / name).open(encoding="utf-8-sig", newline="") as f:
                        titles, *rows = csv.reader(f)
                    if name == "shot-list.csv":
                        self.assertEqual(titles, [translate(x, lang, kit.PATH) for x in (*kit.HEADERS, kit.SOURCE)])
                        self.assertEqual(len(rows), len(kit.WINDOWS))
                        for source_row, export in zip(kit.rows(), rows):
                            self.assertEqual(export, [translate(x, lang, kit.PATH) for x in source_row] + [kit.FILM])
                    else:
                        self.assertEqual(titles, [translate(x, lang, kit.PATH) for x in kit.SHOT_HEADERS])
                        self.assertEqual(len(rows), 12)
                        for index, export in enumerate(rows, 1):
                            self.assertEqual(export, [str(index)] + [""] * 7)
                for url in (kit.FILM, kit.ACADEMY, kit.FORMAT):
                    self.assertIn(f'href="{url}"', body)
                self.assertIn(translate(kit.SOURCE, lang, kit.PATH), unescape(body))
                self.assertNotRegex(body, r"门后的第三声|宋岚|何满|雨夜排练厅")

    def test_extract_includes_download_only_headers(self):
        seen = set()

        def translate(text, lang, path):
            seen.add((lang, path, text))
            return text

        with tempfile.TemporaryDirectory() as scratch:
            kit.files(SimpleNamespace(extract=True, dist=Path(scratch), catalog=SimpleNamespace(translate=translate)))
            self.assertFalse(list(Path(scratch).iterdir()))
        for lang in LANGS:
            for header in kit.SHOT_HEADERS:
                self.assertIn((lang, kit.PATH, header), seen)

    def test_csv_cells_are_literal(self):
        for value in (" =1+2", "+3", "-3", "\t@risk", "\r＝3", "\ufeff-1"):
            self.assertEqual(kit._safe(value), "'" + value)
        self.assertEqual(kit._safe("1-2"), "1-2")
