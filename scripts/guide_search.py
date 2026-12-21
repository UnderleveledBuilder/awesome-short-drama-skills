"""Editorial query vocabulary, shared by the two on-site search views.

One reviewed list per locale. The first term must be visible in the page title.
Other terms are synonyms for internal lookup, never SEO meta keywords.
"""
import json
from html import escape
from pathlib import Path
import re

from locales import LANGS

DIRECTORY = Path(__file__).resolve().parents[1] / "web/learn"


def load():
    terms = json.loads((DIRECTORY / "search-terms.json").read_text(encoding="utf-8"))
    for slug, markets in terms.items():
        if set(markets) != set(LANGS):
            raise ValueError(f"{slug}: review search terms in all languages")
        for lang, names in markets.items():
            if not isinstance(names, list) or not names or any(
                    not isinstance(name, str) or not name.strip() or "|" in name for name in names):
                raise ValueError(f"{slug}/{lang}: invalid search terms")
    return terms


TERMS = load()


def check_titles(titles):
    for slug, locales in TERMS.items():
        for lang, (topic, *_) in locales.items():
            title = titles.get(f"/guides/{slug}/", {}).get(lang, "")
            if topic.casefold() not in title.casefold():
                raise ValueError(f"{slug}/{lang}: check the local title against {topic!r}")


def annotate(html, lang):
    # Match a specific question in the process tree, not every mention of a film.
    def inject(m):
        slug = m[1]
        if slug not in TERMS:
            return m[0]
        words = "|".join(TERMS[slug][lang])
        return f'{m[0]} data-terms="{escape(words)}"'
    return re.sub(r'data-(?:guide|search-slug)="([^"]+)"', inject, html)
