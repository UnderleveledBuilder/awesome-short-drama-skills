"""Public citations. Keep original work titles searchable across locales."""
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from guide_links import competitor

# Links are an editorial opt-in. Vendor documentation is identified by title
# and section, with no outbound URL. Daily articles supply plain text only.
PUBLISHERS = {
    "www.primordialsoup.ai", "www.fxguide.com",
    "www.newrank.cn", "support.google.com", "m.21jingji.com",
    "www.youtube.com", "www.bilibili.com", "space.bilibili.com", "x.com",
    "www.thepaper.cn", "original.ifeng.com", "www.nrta.gov.cn",
    "www.gov.cn", "github.com", "agentskills.io", "docs.github.com",
    "creativecommons.org", "opensource.org", "news.bjd.com.cn", "snyk.io",
    "www.yicai.com", "m.thepaper.cn", "www.news.cn", "m.jiemian.com",
    "www.theworldofchinese.com", "www.oscars.org", "arxiv.org",
}


def allowed_link(value):
    if not value or re.search(r"[\s\\\x00-\x1f]", value):
        return False
    if value.startswith("#"):
        return bool(re.fullmatch(r"#[a-z][a-z0-9-]*", value))
    if value.startswith("/"):
        return value.startswith(("/evals/", "/guides/", "/static/", "/about/", "/glossary/")) and ".." not in value
    parsed = urlsplit(value)
    return parsed.scheme == "https" and parsed.netloc in PUBLISHERS and not competitor(value)


def catalog(web: Path):
    file = web / "learn" / "references.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}


def collect(catalog, slug, header):
    entries = list(catalog.get(slug, []))
    # An ordinary daily guide stays in a single HTML file.
    for line in header.splitlines():
        if line.startswith("reference:"):
            title, _, point = line.partition(":")[2].partition("|")
            entries.append({"source": title.strip(), "supports": point.strip()})
    if not entries:
        raise ValueError(f"{slug}: missing references")
    seen = set()
    for record in entries:
        if set(record) - {"source", "supports", "url"}:
            raise ValueError(f"{slug}: unexpected reference field")
        for key in ("source", "supports"):
            value = record.get(key)
            if not isinstance(value, str) or not value.strip() or re.search(r"https?:|www\.|[<>|]", value, re.I):
                raise ValueError(f"{slug}: invalid reference {key}")
        if " · " not in record["source"]:
            raise ValueError(f"{slug}: identify the publisher and work")
        if record["source"] in seen:
            raise ValueError(f"{slug}: duplicate source")
        seen.add(record["source"])
        if "url" in record and not allowed_link(record["url"]):
            raise ValueError(f"{slug}: unapproved source destination")
    return entries


def render(records, anchors=None):
    items = []
    for ref in records:
        title = escape(ref["source"])
        if "url" in ref:
            title = f'<a href="{escape(ref["url"])}">{title}</a>'
        attr = '' if ref['source'].startswith("本站") else ' translate="no"'
        anchor = (anchors or {}).get(ref.get("url"))
        target = f' id="{escape(anchor)}"' if anchor else ""
        items.append(f'<li{target}><cite{attr}>{title}</cite><p>{escape(ref["supports"])}</p></li>')
    return ('<section class="guide-sources" aria-labelledby="sources">'
            '<h2 id="sources">参考资料</h2><ol>' + ''.join(items) + '</ol></section>')
