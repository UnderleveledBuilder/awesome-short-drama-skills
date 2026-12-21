"""Export the published Seedance timings, one row per cut."""
import csv
from decimal import Decimal
from html.parser import HTMLParser
import re

from creator_templates import _safe
from lib import ROOT
from locales import LANGS

PATH = "/guides/seedance-multi-shot-tested/"
SOURCE = ROOT / "web/content/zh/guides__seedance-multi-shot-tested.html"
HEADERS = ("哪一条", "切点序号", "提示词写的切点（秒）", "出来的切点（秒）", "偏差（秒，负数提前，正数延后）")


class _Tables(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tables = []
        self.cell = None
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
        elif tag == "tr":
            self.tables[-1].append([])
        elif tag in ("th", "td"):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("th", "td"):
            self.tables[-1][-1].append("".join(self.cell).strip())
            self.cell = None


def _seconds(cell):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:、[0-9]+(?:\.[0-9]+)?)*", cell):
        raise ValueError(f"{PATH} 切点秒数格式错误：{cell!r}")
    return [Decimal(t) for t in cell.split("、")]


def rows(source):
    tables = [t for t in _Tables(source).tables if t and t[0][:3] == [HEADERS[0], *HEADERS[2:4]]]
    if len(tables) != 1:
        raise ValueError(f"{PATH} 应有一张切点表，找到 {len(tables)} 张")
    cuts = []
    for clip, planned, measured, largest in tables[0][1:]:
        times = zip(_seconds(planned), _seconds(measured), strict=True)
        group = [(clip, i, a, b, b - a) for i, (a, b) in enumerate(times, 1)]
        if max(abs(row[-1]) for row in group) != Decimal(largest.removesuffix(" 秒")):
            raise ValueError(f"{PATH} {clip} 最大偏差与原表不符")
        cuts.extend(group)
    if len(cuts) != 11 or sum(abs(row[-1]) <= Decimal("0.5") for row in cuts) != 9:
        raise ValueError(f"{PATH} 切点数据与正文的 9/11 不符")
    return cuts


def files(site):
    cuts = rows(SOURCE.read_text(encoding="utf-8"))
    for lang, spec in LANGS.items():
        def label(text):
            return _safe(site.catalog.translate(text, lang=lang, path=PATH))

        # Register CSV-only headings with the catalog even during --extract.
        headers = [label(text) for text in HEADERS]
        if site.extract:
            continue
        folder = site.dist / (spec["prefix"] + PATH).lstrip("/")
        with (folder / "cut-times.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(headers)
            for clip, *numbers in cuts:
                writer.writerow([label(clip), *numbers])
