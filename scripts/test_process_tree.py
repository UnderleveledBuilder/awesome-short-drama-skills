"""Run with python3 -B -m unittest discover -s scripts -p test_process_tree.py."""
import re
import unittest

import learning
import process_tree
from locales import Body, LANGS


class ProcessTreeTests(unittest.TestCase):
    def test_workflow_and_reference_links_are_native_and_localized(self):
        html = process_tree.render()
        groups = process_tree.PROCESS + process_tree.REFERENCE
        self.assertEqual(html.count("<details>"), len(groups))
        # Each production step starts with the same short film, not another
        # article list or a link to a third-party service.
        for _, _, rows in process_tree.PROCESS:
            self.assertEqual(rows[0][1], learning.FIRST_FILM)
        self.assertEqual(process_tree.PROCESS[-1][2][0][2], "delivery")
        source = Body(html, "/guides/")
        urls = re.findall(r'href="([^"]+)"', html)
        self.assertEqual(len(urls), sum(len(rows) for _, _, rows in groups))
        for lang, spec in LANGS.items():
            result = source.render(lambda text: text, lang, "https://shortdramaskills.com",
                                   "https://write.shortdramaskills.com/")
            self.assertEqual(re.findall(r'href="([^"]+)"', result),
                             [spec["prefix"] + url for url in urls], lang)

    def test_existing_lessons_have_section_links(self):
        links = re.findall(r'href="/guides/([^/]+)/#([^"]+)"', process_tree.render())
        required = {slug for _, _, slugs in learning.ROUTES.values() for slug in slugs}
        required.add(learning.FIRST_FILM)
        self.assertEqual(required - {slug for slug, _ in links}, set())
        guides, _ = learning.contents()
        for slug, anchor in links:
            # The film is assembled from editorial HTML plus interactive sections.
            # Its named anchors are checked on the final page by the site link audit.
            if slug == learning.FIRST_FILM:
                continue
            for lang in ("zh", "en"):
                file = learning.WEB / "content" / lang / f"guides__{slug}.html"
                if lang == "en" and not file.exists():
                    continue
                source, _ = learning.section_links(file.read_text(encoding="utf-8"))
                if guides[slug].get("prompt"):
                    source = learning.quick_answer(guides[slug]) + source
                self.assertIn(f'id="{anchor}"', source, f"{lang}/{slug}#{anchor}")


if __name__ == "__main__":
    unittest.main()
