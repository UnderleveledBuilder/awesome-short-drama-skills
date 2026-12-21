"""Run directly to audit guide sources and, if built, their localized HTML."""
from guide_links import COMPETITORS, GuideLinks, competitor
from pathlib import Path
import unittest


WEB = Path(__file__).resolve().parents[1] / "web"
class GuideLinkTests(unittest.TestCase):
    def test_all_guides(self):
        pages = sorted((WEB / "content").glob("*/guides__*.html"))
        self.assertIn(WEB / "content/zh/guides__foyege-ai-film.html", pages)
        pages.extend(sorted((WEB / "dist").glob("**/guides/**/*.html")))
        errors = []
        for page in pages:
            links = GuideLinks()
            links.feed(page.read_text(encoding="utf-8"))
            links.close()
            for line, host in links.found:
                errors.append(f"{page.relative_to(WEB)}:{line} {host}")
        self.assertFalse(errors, "Remove competing links, keep attribution:\n" + "\n".join(errors))

    def test_domains(self):
        for domain in COMPETITORS:
            self.assertTrue(competitor("https://" + domain))
            self.assertTrue(competitor("//www." + domain.upper() + ".:443/path"))
            self.assertFalse(competitor("https://" + domain + ".example.org"))
        self.assertTrue(competitor("https://docs.byteplus.com/en/docs/modelark/model-pricing"))
        self.assertTrue(competitor("https://docs.volcengine.com/docs/ark/video-generation-tutorial"))
        self.assertFalse(competitor("/guides/foyege-ai-film/"))


if __name__ == "__main__":
    unittest.main()
