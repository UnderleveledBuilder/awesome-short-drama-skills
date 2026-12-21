"""Regression tests for localized film discovery and downloadable cue sheets."""
import csv
import io
import re
import unittest
from html import unescape

import case_hub
import guide_search
import learning


class FilmSearchTests(unittest.TestCase):
    def test_local_queries_are_bound_to_existing_guides(self):
        guides, _ = learning.contents()
        self.assertTrue(set(guide_search.TERMS) <= guides.keys())
        for slug, markets in guide_search.TERMS.items():
            self.assertIn(markets["zh"][0], guides[slug]["seo_title"])
            for lang, terms in markets.items():
                for attr in ("guide", "search-slug"):
                    html = guide_search.annotate(f'<li data-{attr}="{slug}">', lang)
                    self.assertIn('data-terms="' + "|".join(terms) + '"', unescape(html))
        with self.assertRaises(ValueError):
            guide_search.check_titles({})

    def test_ball_cues_follow_the_original_without_gaps(self):
        cursor = 100
        for interval, *details in case_hub.CUES[1:]:
            start, end = (int(m) * 60 + int(s) for m, s in re.findall(r"(\d+):(\d+)", interval))
            self.assertEqual(start, cursor)
            self.assertGreater(end, start)
            self.assertEqual(len(details), 3)
            self.assertTrue(all(details))
            cursor = end
        self.assertEqual(cursor, 115)

    def test_export_matches_rendered_cells_in_all_languages(self):
        for config in case_hub.LANGS.values():
            folder = learning.WEB / "dist" / (config["prefix"] + case_hub.HOME).lstrip("/")
            if not (folder / "index.html").exists():
                continue  # The in-memory tests also run before the first site build.
            page = (folder / "index.html").read_text(encoding="utf-8")
            table = page.split('<table class="ball-cues"', 1)[1].split("</table>")[0]
            cells = [[unescape(value) for value in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row)]
                     for row in re.findall(r"<tr>(.*?)</tr>", table)]
            sheet = (folder / "ball-cues.csv").read_text(encoding="utf-8-sig")
            self.assertEqual(cells, list(csv.reader(io.StringIO(sheet))))
            self.assertEqual(len(cells), len(case_hub.CUES))
            if config["prefix"] == "":
                main = page.split("<main", 1)[1].split("</main>")[0]
                self.assertNotIn("短剧", unescape(re.sub("<[^>]+>", "", main)))


if __name__ == "__main__":
    unittest.main()
