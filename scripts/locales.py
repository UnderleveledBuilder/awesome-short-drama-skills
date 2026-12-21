"""Static translations. Only plain text crosses the catalog boundary."""
from __future__ import annotations

import functools
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

LANGS = {
    "zh": {"prefix": "", "hreflang": "zh-CN", "locale": "zh_CN", "name": "简体中文"},
    "en": {"prefix": "/en", "hreflang": "en", "locale": "en_US", "name": "English"},
    "ja": {"prefix": "/ja", "hreflang": "ja", "locale": "ja_JP", "name": "日本語"},
    "ko": {"prefix": "/ko", "hreflang": "ko", "locale": "ko_KR", "name": "한국어"},
    "de": {"prefix": "/de", "hreflang": "de", "locale": "de_DE", "name": "Deutsch"},
    "pt-BR": {"prefix": "/pt-br", "hreflang": "pt-BR", "locale": "pt_BR", "name": "Português (Brasil)"},
}

CJK = re.compile(r"[\u3400-\u9fff]")
FIELDS = re.compile(r"\{(\d+)\}")
NUMBERS = re.compile(r"\b[a-f0-9]{12,64}\b|(?<![a-zA-Z0-9])\d+(?:[,.:/-]\d+)*[%k]?")
DATE = re.compile(r"\d{4}-\d\d-\d\d")


class Catalog:
    def __init__(self, directory: Path, names=()):
        self.translations = {}
        self.missing = {k: {} for k in LANGS}
        for k in LANGS:
            path = directory / f"{k}.json"
            self.translations[k] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.names = set(names)
        self.templates = {}
        patterns = [re.escape(x) for x in sorted(self.names, key=lambda x: (-len(x), x)) if len(x) >= 4]
        self.records = re.compile("|".join([*patterns, NUMBERS.pattern]))

    def save_missing(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        for lang, missing in self.missing.items():
            data = json.dumps(missing, ensure_ascii=False, indent=2)
            (directory / f"{lang}.json").write_text(data + "\n", encoding="utf-8")
            print(f"{lang}: {len(missing)} 条待译，{sum(map(len, missing))} 字")

    def check(self):
        bad = []
        for lang, errors in self.missing.items():
            if errors:
                key, page = next(iter(errors.items()))
                bad.append(f"{lang} 缺少或无效 {len(errors)} 条，首条 {page} {key[:60]!r}")
        if bad:
            raise SystemExit("\n".join(bad + ["请运行 python3 scripts/build_site.py --extract <目录>，更新 web/i18n。"]))

    @functools.lru_cache(maxsize=50000)
    def translate(self, source: str, lang: str, path: str) -> str:
        text = source.strip()
        if lang == "zh" and not path.startswith("/samples/"):
            return source
        if text == "npx skills add 作者/仓库名":
            return source.replace("作者/仓库名", "owner/repo")
        if text == "/skill 名字":
            return source.replace("名字", "name")
        if not text or text in self.names or text.startswith(("npx ", "https://", "http://", "/")):
            return source
        if not CJK.search(text):
            if lang == "en" or not re.search(r"[A-Za-z]", text):
                return source
            if not path.startswith("/samples/") and not re.search(r"[A-Za-z]{2,} [A-Za-z]{2,} [A-Za-z]", text):
                return source
        elif lang == "zh":
            return source
        values = []

        def field(match):
            values.append(match[0])
            return "{" + str(len(values) - 1) + "}"

        if text in self.templates:
            key, args = self.templates[text]
            values = [self.translate(arg, lang, path) if CJK.search(arg) else arg for arg in args]
        elif path.startswith("/evals/round-"):
            key = self.records.sub(field, text)
        elif path.startswith("/guides/"):
            key = DATE.sub(field, text)
        else:
            key = NUMBERS.sub(field, text)
        translated = self.translations[lang].get(key)
        if (not isinstance(translated, str) or not translated.strip()
                or sorted(FIELDS.findall(translated)) != sorted(FIELDS.findall(key))
                or (translated == key and len(CJK.findall(key)) >= 10)):
            self.missing[lang].setdefault(key, path)
            return source
        result = FIELDS.sub(lambda m: values[int(m[1])] if int(m[1]) < len(values) else m[0], translated)
        # Comments in the copyable shell examples must never turn into commands.
        if text.startswith("# ") and not result.startswith("# "):
            result = "# " + result.lstrip("#＃ ")
        if text.startswith("description: ") and not result.startswith("description: "):
            result = "description: " + re.sub(r"^[^:：]{1,25}[:：]\s*", "", result)
        return source.replace(text, result)


@functools.lru_cache(maxsize=30000)
def localized_url(href, lang, base, writer=None):
    """Change only the language. Keep anchors, query encoding and external destinations intact."""
    url = urlsplit(href)
    if writer and href.startswith(writer):
        # The app also accepts case-sensitive repository names containing '/'.
        query = [item for item in url.query.split("&") if item and item.split("=")[0] != "lang"]
        query.append(f"lang={lang}")
        return urlunsplit(url._replace(query="&".join(query)))
    if url.netloc and not href.startswith(base + "/"):
        return href
    if url.path == "/llms.txt":
        return urlunsplit(url._replace(path=LANGS[lang]["prefix"] + url.path))
    if not url.path.startswith("/") or not url.path.endswith("/") or url.path.startswith("/static/"):
        return href
    path = url.path
    for item in LANGS.values():
        prefix = item["prefix"]
        if prefix and path.startswith(prefix + "/"):
            path = path[len(prefix):]
            break
    # The draft handoff also carries its language for older entry links.
    query = "&".join(f"lang={lang}" if item.startswith("lang=") else item for item in url.query.split("&"))
    return urlunsplit(url._replace(path=LANGS[lang]["prefix"] + path, query=query))


def structured(value, translate, lang, base, field=None):
    if isinstance(value, dict):
        # The publisher is a single organisation and sample scripts are originally in English.
        if value.get("@type") == "Organization":
            return value
        return {k: (v if k == "inLanguage" and value.get("@type") in ("CreativeWork", "VideoObject")
                    else structured(v, translate, lang, base, k)) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [structured(v, translate, lang, base, field) for v in value]
    if field == "inLanguage":
        return LANGS[lang]["hreflang"]
    if field in ("mainEntityOfPage", "url", "item"):
        return localized_url(value, lang, base)
    if field in ("description", "name", "genre", "headline", "alternateName", "keywords", "runtimePlatform"):
        return translate(value)
    return value


class Body(HTMLParser):
    """Parse once per source page. The catalog gets no HTML or URLs, just plain text."""
    INLINE = {"a", "b", "strong", "em", "code", "span", "small", "i", "mark", "time"}
    PUNCTUATION = str.maketrans("。；，：、！？（）「」", ".;,:,!?()“”")

    def __init__(self, body, path):
        super().__init__()
        self.parts = []
        self.inline = False
        self.record = path.startswith("/evals/round-")
        self.raw = []
        self.feed(body)
        self.close()
        if self.raw:
            raise ValueError(f"{path}: 未关闭的原文标记 {self.raw[-1]}")

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag not in self.INLINE:
            self.inline = False
        if self.raw:
            if tag == self.raw[-1]:
                self.raw.append(tag)
        elif values.get("translate") == "no" or tag in ("script", "style") or (tag == "code" and self.record):
            self.raw.append(tag)
        if self.raw:
            self.inline = False
            self.parts.append(self.get_starttag_text())
            return
        self.parts.append("<" + tag)
        for key, value in attrs:
            kind = None
            if value is None:
                self.parts.append(" " + key)
                continue
            if key in ("placeholder", "title", "aria-label", "alt") or key.startswith("data-i18n-"):
                kind = "attribute"
            elif key == "href":
                kind = "link"
            elif key == "value" and tag == "input" and values.get("name") == "lang":
                kind = "lang"
            if kind:
                self.parts.extend([f' {key}="', (kind, value), '"'])
            else:
                self.parts.append(f' {key}="{html.escape(value)}"')
        self.parts.append(">")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag not in self.INLINE:
            self.inline = False
        if self.raw and tag == self.raw[-1]:
            self.raw.pop()
        self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if self.raw:
            self.parts.append(data if self.raw[-1] in ("script", "style") else html.escape(data))
        elif data.strip():
            self.parts.append(("inline" if self.inline else "text", data))
            self.inline = True
        else:
            self.parts.append(data)
            self.inline = False

    def render(self, translate, lang, base, writer):
        out = []
        previous = ""
        boundary = 0
        for item in self.parts:
            if isinstance(item, str):
                out.append(item)
                continue
            kind, raw = item
            if kind == "link":
                value = localized_url(raw, lang, base, writer)
            elif kind == "lang":
                value = lang
            else:
                value = "\n".join(translate(line) for line in raw.split("\n"))
            if kind in ("text", "inline") and lang not in ("zh", "ja"):
                # Chinese source often has no space around a link or emphasis.
                if not any(c.isalnum() for c in value):
                    value = value.translate(self.PUNCTUATION)
                if (kind == "inline" and previous and value
                        and (previous[-1].isalnum() or previous[-1] in ".,;:?!)]”")
                        and (value[0].isalnum() or value[0] in "(“„")):
                    while boundary < len(out) and out[boundary].startswith("</"):
                        boundary += 1
                    out.insert(boundary, " ")
                previous = value
                boundary = len(out) + 1
            out.append(html.escape(value))
        return "".join(out)
