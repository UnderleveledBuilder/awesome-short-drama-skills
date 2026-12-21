"""Keep attribution in the guides without sending readers to commercial generation tools."""
from html.parser import HTMLParser
from urllib.parse import urlsplit

COMPETITORS = (
    "atlascloud.ai", "capcut.com", "dreamina.com", "finaldraft.com",
    "kapwing.com", "screenweaver.ai", "seed.bytedance.com", "studiobinder.com",
    "wavespeed.ai", "vibeshot.club", "libtv.com", "libtv.ai", "liblib.art", "laper.ai",
    "volcengine.com", "byteplus.com", "openrouter.ai", "klingai.com", "kling.ai", "jimeng.jianying.com",
    "runwayml.com", "pika.art", "hailuoai.video", "minimax.io", "minimaxi.com", "tongyi.aliyun.com",
    "bailian.console.aliyun.com", "wan.video", "flow.google.com", "labs.google", "grok.com", "fal.ai",
)


def competitor(link):
    url = urlsplit(link.strip().replace("\\", "/"))
    host = (url.hostname or "").lower().rstrip(".")
    return any(host == domain or host.endswith("." + domain) for domain in COMPETITORS)


class GuideLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "action", "formaction", "src") and value and competitor(value):
                self.found.append((self.getpos()[0], urlsplit(value).hostname))


def check_guides(directory):
    for page in (page for root in ("guides", "tools", "watch", "templates")
                 for page in directory.glob(f"**/{root}/**/*.html")):
        parsed = GuideLinks()
        parsed.feed(page.read_text(encoding="utf-8"))
        parsed.close()
        if parsed.found:
            raise SystemExit(f"教程里的竞品链接 {page.relative_to(directory)} {parsed.found}")
