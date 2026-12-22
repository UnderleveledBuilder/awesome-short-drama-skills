"""根据 data/ 和 web/ 生成网站（shortdramaskills.com）到 web/dist/。只依赖标准库（Python 3.11+）。

中文页在根路径，其余在 /en/、/ja/、/ko/、/de/、/pt-br/。页面数据与 README 同源：data/*.toml、data/meta.json、
data/skill_index.json（scripts/index_skills.py 抓取的 SKILL.md 列表）。

用法：
  python3 scripts/build_site.py --extract 工作目录  # 仅导出待译文本
  python3 scripts/build_site.py           # 生成 web/dist/
  python3 scripts/build_site.py --serve   # 生成后在 http://localhost:8000 预览
  python3 scripts/build_site.py --fonts   # 中文大标题改了字：重切标题字体（要 pip install 'fonttools<4.60' brotli）
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import hashlib
import html
import http.server
import json
import re
import shutil
import tempfile
import tomllib
import urllib.parse
from pathlib import Path

from build import NEW_DAYS, SPECIALIST_MAX, STALE_DAYS, by_stars, display_name, fmt_stars, install_cmd, new_entries, \
    sort_key, tr
from lib import DATA, ROOT, load_meta, load_toml, load_valid, third_party_text
import build_evals
from locales import Body, Catalog, LANGS, structured
import learning
import case_hub
import guide_search
import creator_cutlist
import creator_library
import creator_templates
import creator_tools
import creator_watch
import workshops
from guide_links import check_guides

WEB = ROOT / "web"
DIST = WEB / "dist"
SITE = tomllib.loads((WEB / "site.toml").read_text(encoding="utf-8"))
BASE = SITE["base_url"].rstrip("/")
REPO_URL = f"https://github.com/{SITE['repo']}"
SITEMAP_MAX = 300  # 每个 sitemap 文件最多几条（头条站长平台的限制）
# 搜索引擎站长平台的所有权验证标签，写进每页 <head>（site.toml 的 [verify]）
VERIFY_META = "".join(f'<meta name="{k}" content="{html.escape(v)}">\n' for k, v in SITE.get("verify", {}).items())
KIND = {  # 项目页开头摘要里的说法
    "skill": ("agent skill", "agent skill"),
    "prompts": ("提示词", "prompt-file"),
    "app": ("开源应用", "open-source app"),
}
FORMAT = {
    "skill": ("标准 skill", "Agent skill"),
    "prompts": ("提示词文件（非标准 skill）", "Prompt files (not a standard skill)"),
    "app": ("完整应用", "Full application"),
}
LANG_NAME = {"zh": ("中文", "Chinese"), "en": ("英文", "English"), "multi": ("多语言", "Multilingual")}
NAV = [
    ("/", "首页", "Home"),
    ("/stage/", "按阶段", "By stage"),
    ("/model/", "按视频模型", "By video model"),
    ("/type/", "按类型", "By type"),
    ("/packs/", "推荐组合", "Stacks"),
    ("/guides/", "学习中心", "Learning center"),
    ("/evals/", "实测", "Tests"),
    ("/about/", "关于", "About"),
]
# 写剧本的网站 write.shortdramaskills.com（dramawriter，本站维护者做的）。站内去那里的入口都带 from=，
# 记下是从哪一处点过去的；所有语言都带 lang=。那边认 #idea= 里的话，填进输入框，不自动开写。
# 站上不把 skill 叫「编剧」（Liam 12-11："放着skill的概念不用，用了个编剧的概念，徒增隔阂"）：说「三个 skill 各写一份方案」。
WRITE_URL = "https://write.shortdramaskills.com/"
WRITERS = {"zenstory-ai/drama-skills", "Shanyin-ai/shanyin-screenwriting-master", "jtydhr88/screenwriting-skills"}  # 它用的三个 skill
# 写剧站一轮三份方案怎么来（dramawriter app/src/worker/api.ts orderForRound）：官方写法（不带 skill）加这个长度的两个 skill，
# 随机抽、随机排；长剧（30 到 80 集）的两个从上面三个里抽。从 skill 页带 skill= 去的，三份都用它（app/contract/drama.ts pickedOrder）。
# 站上照这个说：「清单里的两个 skill 加官方写法各写一份方案」；skill 页说「用它写三份方案」。
WRITE_STAGES = ("character", "structure", "drafting")  # 人物、集纲、剧本：这几个阶段的列表页底部放一条入口
WRITE_GROUPS = {"writing", "craft"}  # 编剧、编剧基本功：这两类里做上面几个阶段的 skill 页，底部放一条入口
WRITE_MAX = 2000  # 那边输入框的字数上限
# 写剧站的到访记录只收这样的 from=（dramawriter app/contract/arrivals.ts 的 FROM_PATTERN），不合的整条丢掉，
# 所以站内的 from= 名都过 from_name：转小写、最多 40 个字；生成完再扫一遍 dist，有不合的就报错退出。
FROM_OK = re.compile(r"[a-z0-9-]{1,40}")

# 门（T196，12-11）：流量大的页第一屏按来意放一扇门，去写剧站都带 from=，每扇门一个 from= 名（见 doors 的说明）。
# 看漫剧、视频模型、全流程、分镜的人：「已有剧本或小说？贴进来，出分镜和 <视频模型> 提示词」。
# 写剧站能出提示词的视频模型只有这几种（它的 app/contract/video-targets.ts）。其他模型的列表页优先指向适配的 Skill。
VIDEO_TARGETS = {"seedance": "Seedance", "minimax": "MiniMax H3"}
VIDEO_GROUPS = {"pipeline", "visual"}  # 全流程、分镜和视觉：这两类的列表页和 skill 页放上面那扇门
VIDEO_STAGES = ("storyboard", "prompt", "production")  # 分镜、提示词、出片：这几个阶段的列表页和做这些的 skill 页也放
STORYBOARD_SKILL = "eternityspring/shuohao-skills"  # 写剧站的分镜一步用它的 novel-storyboard，页上照实说
# 清单站流量最大、还没接上在线跑的 skill：页上照实说「还没接上」，点「我想在线用它」去写剧站，from=sds-want-<仓库名>，
# 写剧站按人数决定先接谁。前 4 个 CTO 点名；后 6 个按 dramawriter-previews/skill-runner/tiers.tsv 只挑有许可证的第 1–4 档，
# 按 11-09 到 12-07 AI 助手替用户读这一页的次数（geoseo）排。只有这几页放，列表卡片上不加任何「可在线跑」的标记（像排名）。
WANT = ["lixiaoxiao9888-create/manju-laoli-skill", "lixiaoxiao9888-create/short-drama-factory", "mengxiujie/ManjuForge",
        "adoria111/emma-screenwriting-skills", "OSideMedia/higgsfield-ai-prompt-skill", "LearnPrompt/awesome-seedance",
        "smixs/visual-skills", "Vi7QY/screenwriter-skill", "A-cat-with-carrots/OnlyShot", "phileiny/h3-storyboard-skill"]
# 讲免费范围的话一字照抄写剧站的文案（app/copy/zh.json、en.json），那边改了这里跟着改，不在这里另写许诺：
# FREE 是 pricing.free.name 加 pricing.free.body；SCENE_FREE 是 login.scene.title（贴剧本以后第 1 场分镜免费，T169）。
FREE = {"zh": "免费：三种写法各写一份方案（不用登录，每天 3 次）+ 前 5 集分集大纲和第 1 集剧本（登录以后）",
        "en": "Free: Three ways of writing pitch it (no sign-in, 3 a day) + outline episodes 1–5 and the script of episode 1 (after signing in)"}
SCENE_FREE = {"zh": "登录后免费写第 1 场的分镜", "en": "Sign in to storyboard scene 1 free"}
# 写剧站对外的名字（12-11：下面的中英文名字是占位，Liam 想要更平台化的名字，定了只改这一处）。导航、框里的话、关于页、教程
# 都从这里取；web/content 里写 {{agent}}。生成时如果别处又把名字写死了，会打一行提示。
AGENT = {"zh": "磨戏场", "en": "DramaDojo"}
OURS = {"zh": f"本站的{AGENT['zh']}：在线替你跑清单里的 skill，不影响收录和排名。",
        "en": f"This site's {AGENT['en']}: it runs skills from this list online for you, and has no effect on listing or ranking."}
# 生成完扫一遍：把 skill 叫成「编剧」「writer」的说法不该再出现（skill 名字和引用的原文除外）
WRITER_WORDS = re.compile(r"[三两几这那每一]位编剧|编剧各写|\b(?:three|two other|this|the three) (?:AI )?writers?\b", re.I)

# 英文样稿：web/samples/en/<slug>.md，dramawriter 写的剧，只放开头几集剧本，原样不改。文件开头 <!-- --> 里是
# title、genre、idea（那一句话）、skill（owner/repo）、model（写它的模型，可不写）、episodes（"3 of 60"）、written、order；
# 下面是剧本原文。
# 换稿就是换文件，网址 /en/samples/<slug>/ 跟着文件名走，不跟剧名。正文保留英文，页面说明出六种语言。
SAMPLES = WEB / "samples" / "en"

# 中文大标题的字体：抖音美好体 Bold（SIL OFL 1.1）只留标题用到的字，改名 sds-zh-display（许可证保留了原名）。
# 标题里出现子集外的字，生成时会提示；用 --fonts 重切。
FONTS = WEB / "static" / "fonts"
ZH_DISPLAY_CHARS = FONTS / "zh-display.txt"
DOUYIN = {
    "url": "https://raw.githubusercontent.com/bytedance/fonts/5bb3d89fda16c90b8d8f315faa4b55639171c309/DouyinSans/DouyinSansBold.ttf",
    "sha256": "fbecfacdfac33982774e301073a8d357a09c698cd3134bb6ddec0f5bfc268fa1",
}


FROM_SEEN: dict[str, set[str]] = {}  # 生成时用过的 from= 名 → 原来的写法（截短后撞名要提示）


def from_name(src: str) -> str:
    """站内的 from= 名：全小写，最多 40 个字，截完去掉结尾的短横线。还不合 FROM_OK 就是写错了，报错退出。"""
    name = src.lower()[:40].rstrip("-")
    if not FROM_OK.fullmatch(name):
        raise SystemExit(f"from= 名 {src!r} 不合写剧站的规矩 {FROM_OK.pattern}（会被整条丢掉）")
    FROM_SEEN.setdefault(name, set()).add(src)
    return name


def L(lang: str, zh: str, en: str) -> str:
    return zh if lang == "zh" else en


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


e = functools.partial(html.escape, quote=True)
CJK = re.compile(r"[\u3400-\u9fff]")


# ───────────────────────── 数据 ─────────────────────────

ROUNDS = {"001-open-brief": ("第一轮", "round one", "round-1"), "002-topic": ("第二轮", "round two", "round-2"),
          "003-skeleton": ("第三轮", "round three", "round-3")}


def read_sample(p) -> dict:
    raw = p.read_text(encoding="utf-8")
    m = re.match(r"<!--\s*\n(.*?)\n-->\s*\n", raw, re.S)
    fields = {k.strip(): v.strip() for k, v in (line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)}
    shown, total = re.fullmatch(r"(\d+) of (\d+)", fields["episodes"]).groups()
    return {**fields, "slug": p.stem, "shown": int(shown), "total": int(total), "script": raw[m.end():]}


def inline_md(text: str) -> str:
    """剧本里用到的两种行内标记：**粗体**、*斜体*。先转义再换。"""
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(text))
    return re.sub(r"(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])", r"<em>\1</em>", text)


# 单占一行的说话人：大写的名字，后面可以跟括号（V.O.、CONT'D）。INT./EXT. 是场景，不算。
SPEAKER = re.compile(r"(?!(?:INT|EXT)\b)[A-Z][A-Z0-9 .'\-]{0,40}(?: \([^)]{1,30}\))?")
# 一段以"名字: "开头的台词："CLARA: Clear."，或者名字只大写首字母、后面带括号："Julian (murmuring): Five years…"。
SAYS = re.compile(r"(?!(?:INT|EXT)\b)[A-Z][A-Za-z.'\-]*(?: [A-Z][A-Za-z.'\-]*){0,3}(?: \([^)]{1,60}\))?:\s+\S")


def script_html(md: str) -> str:
    """样稿的剧本：# 是一集（页上的 h2，id 是 ep-N），## 是一场（h3），--- 是分隔线，其余按空行分段，段内换行照留。
    一到三级标题写的是 "EP1" 或 "Episode 1" 的也是一集（有的编剧拿 ## 写集）；"EP001-SC001" 这种是一场。
    第一行是说话人（整行粗体，或者单占一行的大写名字）、下面还有行的段落是一段台词，排得往里缩一点；
    以"名字: "开头的段落（"CLARA: Clear."、"Julian (murmuring): …"）也是一段台词。"""
    out: list[str] = []
    para: list[str] = []

    def flush() -> None:
        if para:
            line = (len(para) > 1 and (re.fullmatch(r"\*\*[^*]+\*\*", para[0]) or SPEAKER.fullmatch(para[0]))) or SAYS.match(para[0])
            out.append(('<p class="line">' if line else "<p>") + "<br>".join(inline_md(x) for x in para) + "</p>")
            para.clear()

    for raw in md.split("\n"):
        s = raw.strip()
        head = re.match(r"(#{1,6})\s+(.+)", s)
        # "EP001-SC001 ……" 是一场，不是一集：集号后面紧跟 "-" 的不算。
        episode = head and len(head.group(1)) <= 3 and re.match(r"(?:EP|Episode )0*(\d+)\b(?!-)", head.group(2))
        if head and (len(head.group(1)) == 1 or episode):
            flush()
            n = episode or re.match(r"EP0*(\d+)\b", head.group(2))
            out.append((f'<h2 id="ep-{n.group(1)}">' if n else "<h2>") + inline_md(head.group(2)) + "</h2>")
        elif head:
            flush()
            out.append(f"<h3>{inline_md(head.group(2))}</h3>")
        elif re.fullmatch(r"-{3,}", s):
            flush()
            out.append("<hr>")
        elif not s:
            flush()
        else:
            para.append(s)
    flush()
    return "\n".join(out)


def duel_record(run_dir: Path, name: str = "duels.jsonl") -> dict[tuple[str, str], dict[str, list[int]]]:
    """每个参赛者和对照组盲比的「赢、平、输」次数。两种先后顺序都判它赢才算赢，都判对照组赢才算输。
    name 是判决文件：duels.jsonl 是主评审，duels-gpt.jsonl 是复核。"""
    votes: dict[tuple[str, str, str, str], list[str]] = {}
    for line in (run_dir / name).open(encoding="utf-8"):
        d = json.loads(line)
        mine, side = (d["a_run"], "甲") if not d["a_run"].startswith("baseline.") else (d["b_run"], "乙")
        slug, run = mine.rsplit(".", 1)
        votes.setdefault((run_dir.name, slug, d["track"], run), []).append(
            "W" if d["winner"] == side else "T" if d["winner"] == "平" else "L")
    out: dict[tuple[str, str], dict[str, list[int]]] = {}
    for (rnd, slug, track, _), v in votes.items():
        r = out.setdefault((rnd, slug), {}).setdefault(track, [0, 0, 0])
        r[0 if v.count("W") == len(v) else 2 if v.count("L") == len(v) else 1] += 1
    return out


def standings(premise: str) -> dict[tuple[str, str], dict]:
    """两两全比的轮次：每个参赛者的积分名次（Opus 和 GPT 各一份），和它对对照组三次比较的「赢、平、输」。"""
    r = build_evals.Round(premise)
    track = next(iter(r.sp.tracks))
    out: dict[tuple[str, str], dict] = {}
    for j in r.duels:
        rows = r.standings(j, track)
        place, last = 0, None
        for i, (slug, rec, pts) in enumerate(rows, 1):
            if pts != last:
                place, last = i, pts
            out.setdefault((premise, slug), {})[j] = (place, len(rows), rec, pts)
    h2h = r.head_to_head("opus", track)
    for slug in r.slugs:
        out.setdefault((premise, slug), {})["vs_base"] = h2h.get((slug, "baseline"), [0, 0, 0])
    return out


class Data:
    def __init__(self) -> None:
        self.taxonomy, skills, self.packs, self.ignored = load_valid()
        meta_all = load_meta()
        self.meta = meta_all.get("repos", {})
        self.updated = meta_all.get("fetched_at") or dt.date.today().isoformat()
        self.ref = dt.date.fromisoformat(self.updated)
        index_path = DATA / "skill_index.json"
        self.index = json.loads(index_path.read_text(encoding="utf-8")).get("repos", {}) if index_path.exists() else {}
        self.skills = sorted(skills, key=lambda s: sort_key(s, self.meta))
        self.by_repo = {s["repo"].lower(): s for s in self.skills}
        self.groups = self.taxonomy["groups"]
        self.indexed = [s for s in self.skills if self.groups[s["group"]].get("indexed", True)]
        self.new = new_entries(self.skills, self.meta, self.ref)
        # 编者说明和第三方中文文字的英文译文，只有网站用
        self.overviews = load_toml("overviews.toml") if (DATA / "overviews.toml").exists() else {}
        tr_path = DATA / "translations.json"
        self.translations = json.loads(tr_path.read_text(encoding="utf-8")) if tr_path.exists() else {}
        self.samples = sorted((read_sample(p) for p in SAMPLES.glob("*.md")), key=lambda x: int(x["order"]))
        # 参加过实测的项目：evals/runs/<轮次>/contestants.toml；有 duels.jsonl 的轮次再算出和对照组盲比的胜负
        self.evaluated: dict[str, list[str]] = {}
        self.duels: dict[tuple[str, str], dict[str, list[int]]] = {}
        self.duels_gpt: dict[tuple[str, str], dict[str, list[int]]] = {}
        # 两两全比的轮次（第二轮起）不算和对照组的胜负，算积分名次
        self.standings: dict[tuple[str, str], dict] = {}
        for roster in sorted((ROOT / "evals" / "runs").glob("*/contestants.toml")):
            for c in tomllib.loads(roster.read_text(encoding="utf-8"))["contestants"]:
                self.evaluated.setdefault(c["repo"].lower(), []).append(roster.parent.name)
            if (roster.parent / "duels.jsonl").exists() and build_evals.judge.spec(roster.parent.name).pairing == "all":
                self.standings.update(standings(roster.parent.name))
                continue
            if (roster.parent / "duels.jsonl").exists():
                self.duels.update(duel_record(roster.parent))
            if (roster.parent / "duels-gpt.jsonl").exists():
                self.duels_gpt.update(duel_record(roster.parent, "duels-gpt.jsonl"))

    def quote(self, text: str, lang: str) -> tuple[str, bool]:
        """第三方文字的展示版本和它是不是译文。英文页遇到中文换成译文，词典缺少的说明交给全站翻译。"""
        text = (text or "").strip()
        if not third_party_text(text):
            return "", False
        if lang == "zh" or not CJK.search(text):
            return third_party_text(text), False
        if text in self.translations:
            return third_party_text(self.translations[text]), True
        return third_party_text(text), True

    def m(self, s: dict) -> dict:
        return self.meta.get(s["repo"], {})

    def stars(self, s: dict) -> int:
        return self.m(s).get("stars", -1)

    def in_stage(self, key: str) -> list[dict]:
        return by_stars((s for s in self.indexed if key in s["stages"]), self.meta)

    def in_model(self, key: str) -> list[dict]:
        return by_stars((s for s in self.indexed if key in s.get("models", [])), self.meta)

    def in_group(self, key: str) -> list[dict]:
        return [s for s in self.skills if s["group"] == key]


def repo_path(s: dict) -> str:
    return f"/skills/{s['repo'].lower()}/"


def url(lang: str, path: str) -> str:
    return LANGS[lang]["prefix"] + path


def abs_url(lang: str, path: str) -> str:
    return BASE + url(lang, path)


def asset(name: str) -> str:
    digest = hashlib.sha1((WEB / "static" / name).read_bytes()).hexdigest()[:8]
    return f"/static/{name}?v={digest}"


def ld(obj: dict) -> str:
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{text}</script>'


def publisher() -> dict:
    name = SITE["wechat"]["name"] or "Awesome Short Drama Skills"
    return {"@type": "Organization", "name": name, "url": BASE + "/"}


def join(lang: str, items) -> str:
    items = list(items)
    if lang == "zh":
        return "、".join(items)
    if len(items) <= 2:
        return " and ".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def clip(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip("，,、 ") + "…"


# ───────────────────────── 页面骨架 ─────────────────────────

class Site:
    def __init__(self, data: Data) -> None:
        self.d = data
        names = ["Awesome Short Drama Skills", *[display_name(s) for s in data.skills],
                 *[s["repo"] for s in data.skills], *[s["title"] for s in data.samples],
                 *[s["model"] for s in data.samples if s.get("model")],
                 *(skill["name"] for item in data.index.values() for skill in item.get("skills", []))]
        self.catalog = Catalog(WEB / "i18n", names)
        self.sources = {}
        self.pages = []
        self.titles = {}
        self.language_js = asset("language.js")
        self.workshop_assets = f'<link rel="stylesheet" href="{asset("workshops.css")}">'
        self.frame_assets = (f'<link rel="stylesheet" href="{asset("frame-check.css")}">\n'
                             f'<script src="{asset("frame-check.js")}" defer></script>')
        self.process_assets = (f'<link rel="stylesheet" href="{asset("process-tree.css")}">\n'
                               f'<script src="{asset("process-tree.js")}" defer></script>')
        self.learning_assets = (f'<link rel="stylesheet" href="{asset("learning.css")}">\n'
                                f'<script src="{asset("learning.js")}" defer></script>')
        self.css = asset("style.css")
        self.js = asset("write.js")
        self.display_chars: set[str] = set()  # 中文大标题用到的字

    def h1(self, lang: str, text: str, *, ours: bool = True) -> str:
        """页面大标题。ours：标题是本站自己写的（不是项目名），中文用标题字体。"""
        if ours and lang == "zh":
            self.display_chars.update(ch for ch in text if CJK.match(ch) or ord(ch) > 0x2000)
        return f'<h1 class="display{" ours" if ours else ""}">{e(text)}</h1>'

    # ───────────────────────── 去写剧本的入口 ─────────────────────────

    def write_href(self, lang: str, src: str, path: str = "") -> str:
        # Short material must pass through the local draft box before reaching the writer.
        # Keep the original entry point, but never put any of the draft in the query.
        if not path and (src.startswith("sds-video-") or src == "sds-home-material"):
            return f"{url(lang, '/guides/')}?from={from_name(src)}&lang={lang}#draft"
        return f"{WRITE_URL}{path}?from={from_name(src)}" + f"&lang={lang}"

    def writer_links(self, lang: str, repo: str) -> str:
        """写剧站用的三个 skill 的项目页：「看范例」去写作站的范例页、按这个 skill 演一遍；「用它写」带着这个 skill 进写作站首页。
        写作站 12-08 起认 skill=（大小写照仓库名），只接了 WRITERS 这三个；from= 记是哪个按钮。"""
        owner = repo.split("/")[0].lower()
        q = urllib.parse.quote(repo, safe="/")
        en = f"&lang={lang}"
        sample = f"{WRITE_URL}sample?skill={q}&from=sds-sample-{owner}{en}"
        writer = f"{WRITE_URL}?skill={q}&from=sds-writer-{owner}{en}#write"
        return (f'<div class="write-links"><a class="btn" href="{e(sample)}">{L(lang, "看它写出来的范例", "See a sample it wrote")}</a>'
                f'<a class="btn" href="{e(writer)}">{L(lang, "用这个 skill 写一部", "Write a drama with this skill")}</a></div>')

    def write_box(self, lang: str, src: str, title: str, note: str, skill: str | None = None, more: str = "",
                  fine: str = "") -> str:
        """深色框：一句话的输入框和黄按钮，带着这句话去写（write.js）。不开脚本也能点「直接去写」。
        skill：写剧站用的三个 skill 的项目页传仓库名，框里多两个按钮（writer_links），输入框也带着 skill= 过去。
        more：框里按钮下面再开的一扇门（首页的「已有剧本或小说」）；fine：框底小字前面加的一句（首页的免费范围）。"""
        src = from_name(src)
        open_label = L(lang, f"直接打开{AGENT['zh']} →", f"Open the {AGENT['en']} →")
        lang_field = f'<input type="hidden" name="lang" value="{lang}">'
        skill_field = f'<input type="hidden" name="skill" value="{e(skill)}">' if skill else ""
        return (f'<form class="write-box" data-write data-write-entry="{src}" action="{WRITE_URL}" method="get">'
                f'<p class="write-title">{title}</p><p class="write-note">{note}</p>'
                f'{self.writer_links(lang, skill) if skill else ""}'
                f'<textarea rows="3" maxlength="{WRITE_MAX}" aria-label="{e(L(lang, "一句话的故事", "Your story in one sentence"))}" '
                f'placeholder="{e(L(lang, "用一句话说你的故事：谁，想要什么，被什么拦着", "Your story in one sentence: who wants what, and what stands in the way"))}"></textarea>'
                f'{skill_field}<input type="hidden" name="from" value="{src}">{lang_field}'
                f'<div class="write-row"><button class="btn primary" type="submit">{L(lang, "写三份方案", "Get three pitches")}</button>'
                f'<a class="write-go" href="{e(self.write_href(lang, src))}">{e(open_label)}</a></div>'
                f'{more}'
                f'<p class="write-fine">{fine}{OURS[lang]}{L(lang, "我们也不写自己的创作 skill。", " We do not write creative skills of our own.")}</p>'
                f'</form>')

    def write_bar(self, lang: str, src: str) -> str:
        """页面底部一条深色条：一句话加按钮。"""
        src = from_name(src)
        return (f'<aside class="write-bar" data-write-entry="{src}">'
                f'<p>{L(lang, "不想装 skill？写一句话，清单里的两个 skill 加官方写法各写一份方案，你盲着挑。", "Rather not install a skill? Write one sentence; two skills from this list and the official way each write a pitch, and you pick one blind.")}'
                f'<span>{OURS[lang]}</span></p>'
                f'<a class="btn primary" href="{e(self.write_href(lang, src))}">{L(lang, "去写一句话", "Write a sentence")}</a></aside>')

    # ───────────────────────── 门（T196） ─────────────────────────
    # 第一屏按来意说话的一扇门：首页那一格缩小一号（深色框、黄按钮），一句大字、一句小字、一个按钮，不弹窗、不拦人。
    # 每扇门一个 from= 名，写剧站的到访表按它数人（各语言同一个名字，另带 lang）：
    #   sds-video-<模型>   漫剧、视频模型、全流程、分镜、推荐组合的列表页和这些类里的 skill 页（video_door）
    #   sds-idea-<模型>    同一扇门里「没剧本：一句话从头写」那一行
    #   sds-sample-shuohao shuohao 页「看一份它写的分镜」
    #   sds-want-<仓库名>  WANT 里还没接上在线跑的 skill 页（want_door）；仓库名转小写、最多 31 个字
    #   sds-evals-top、sds-evals-round-<n>  实测页、各轮记录页（evals_door）
    #   sds-home-material  首页第二扇门「已有剧本或小说」

    def door(self, lang: str, src: str, title: str, note: str, button: str, *, alt: tuple[str, str] | None = None,
             fine: str | None = None) -> str:
        src = from_name(src)
        alt_html = f'<a class="door-alt" href="{e(self.write_href(lang, alt[0]))}">{alt[1]}</a>' if alt else ""
        return (f'<aside class="door" data-write-entry="{src}"><p class="door-title">{title}</p>'
                + (f'<p class="door-note">{note}</p>' if note else "")
                + f'<div class="door-row"><a class="btn primary" href="{e(self.write_href(lang, src))}">{button}</a>{alt_html}</div>'
                + f'<p class="door-fine">{OURS[lang] if fine is None else fine}</p></aside>')

    def video_key(self, models) -> str:
        """这一页说哪个视频模型：写剧站能出的、页上排第一的那个；都不是就说 Seedance。"""
        return next((k for k in models if k in VIDEO_TARGETS), "seedance")

    def is_video(self, s: dict) -> bool:
        """漫剧、视频这一类的 skill：全流程、分镜和视觉，或者做分镜、提示词、出片，或者写明了视频模型。开源平台不算。"""
        return s["group"] != "platform" and bool(
            s["group"] in VIDEO_GROUPS or set(s["stages"]) & set(VIDEO_STAGES) or s.get("models"))

    def video_door(self, lang: str, key: str = "seedance", other: str = "") -> str:
        """未接入的模型先看适配项目。保留写作和分镜入口，按当前模型归因。"""
        if other:
            src = from_name(f"sds-video-{key}")
            note = L(lang, f"{AGENT['zh']}能把剧本拆成分镜，暂不支持这个模型的提示词。",
                     f"{AGENT['en']} can storyboard a script, but it doesn't yet write prompts for this model.")
            return (f'<aside class="door" data-write-entry="{src}"><p class="door-title">{e(other)}</p>'
                    f'<p class="door-note">{e(note)}</p><div class="door-row">'
                    f'<a class="btn primary" href="#model-skills">{L(lang, "查看适配的 Skill", "Browse compatible skills")}</a>'
                    f'<a class="door-alt" href="{e(self.write_href(lang, src))}">{L(lang, "贴剧本，出分镜", "Storyboard a script")}</a>'
                    f'<a class="door-alt" href="{e(self.write_href(lang, f"sds-idea-{key}"))}">{L(lang, "写一句话", "Write a sentence")}</a>'
                    f'</div><p class="door-fine"><span>{SCENE_FREE[lang]}</span> {OURS[lang]}</p></aside>')
        m = VIDEO_TARGETS[key]
        return self.door(
            lang, f"sds-video-{key}",
            L(lang, f"已有剧本或小说？贴进来，出分镜和 {m} 提示词", f"Have a script or a novel? Paste it in for a storyboard and {m} prompts"),
            SCENE_FREE[lang], L(lang, "贴剧本，出分镜", "Paste a script"),
            alt=(f"sds-idea-{key}", L(lang, "没剧本：一句话从头写到提示词 →", "No script yet? Go from one sentence to video prompts →")))

    def live_skills(self, lang: str) -> str:
        """现在能在线跑的 skill（写剧站接上的、在本清单里的），带项目页链接。"""
        def link(repo: str) -> str:
            s = self.d.by_repo.get(repo.lower())
            return f'<a href="{url(lang, repo_path(s))}">{e(display_name(s))}</a>' if s else e(repo)
        writers = join(lang, (link(r) for r in ("zenstory-ai/drama-skills", "Shanyin-ai/shanyin-screenwriting-master",
                                                "jtydhr88/screenwriting-skills")))
        return L(lang, f"{writers}（写剧本），{link(STORYBOARD_SKILL)} 里的 novel-storyboard（分镜）",
                 f"{writers} (scripts); novel-storyboard from {link(STORYBOARD_SKILL)} (storyboards)")

    def want_door(self, lang: str, s: dict) -> str:
        """还没接上在线跑的 skill：照实说没接，想用的点一下，按人数决定先接谁。漫剧、视频这一类的，再给一条贴剧本出分镜的路。"""
        name = s["repo"].split("/")[1].lower()[:31].rstrip("-")  # sds-want- 加上它不超过 40 个字
        key = self.video_key(s.get("models", []))
        alt = ((f"sds-video-{key}", L(lang, f"已有剧本或小说？贴进来，出分镜和 {VIDEO_TARGETS[key]} 提示词 →",
                                      f"Have a script? Paste it in for a storyboard and {VIDEO_TARGETS[key]} prompts →"))
               if self.is_video(s) else None)
        return self.door(
            lang, f"sds-want-{name}",
            L(lang, "这个 skill 还没接上在线跑", "This skill does not run online yet"),
            L(lang, "想在线用，点一下，我们按想用的人数决定先接谁。", "If you want to use it online, click; we connect skills in order of how many people ask."),
            L(lang, "我想在线用它", "I want to use it online"), alt=alt,
            fine=L(lang, f"现在能在线跑的 skill：{self.live_skills(lang)}。", f"Skills that run online now: {self.live_skills(lang)}.")
            + " " + OURS[lang])

    def material_door(self, lang: str) -> str:
        """首页那一格里的第二扇门：已有剧本或小说的人，不用从一句话起步。"""
        return (f'<div class="write-more" data-write-entry="sds-home-material">'
                f'<p>{L(lang, "已有剧本或小说：贴进来，出分镜和视频提示词", "Have a script or a novel? Paste it in for a storyboard and video prompts")}'
                f'<span>{SCENE_FREE[lang]}</span></p>'
                f'<a class="btn" href="{e(self.write_href(lang, "sds-home-material"))}">{L(lang, "贴剧本，出分镜 →", "Paste a script →")}</a></div>')

    def evals_door(self, lang: str, rnd: str | None = None) -> str:
        """实测页、各轮记录页：第一屏结论旁。只有第一轮写剧本赢的三个接上了在线跑，所以别的页照实写是第一轮的。"""
        names = L(lang, "drama-skills、山音编剧大师、screenwriting-skills", "drama-skills, Shanyin and screenwriting-skills")
        if rnd == "round-1":
            title = L(lang, "这一轮赢的几个 skill 现在能在线跑", "This round's winning skills now run online")
            note = L(lang, f"{names}：写一句话，写长剧时从中抽两个，加官方写法，各写一份方案，你盲着挑。",
                     f"{names}: write one sentence; for a long drama two of them and the official way each write a pitch, and you pick blind.")
        else:
            title = L(lang, "第一轮写剧本赢的几个 skill 现在能在线跑", "Round one's winning script skills now run online")
            note = L(lang, f"剧本三次全赢对照组的 {names}：写一句话，写长剧时从中抽两个，加官方写法，各写一份方案，你盲着挑。",
                     f"{names}, which beat the control on scripts in all three runs: write one sentence; for a long drama two of them and the official way each write a pitch, and you pick blind.")
        return self.door(lang, f"sds-evals-{rnd or 'top'}", title, note, L(lang, "写一句话", "Write a sentence"))

    def write(self, lang: str, path: str, page: str) -> None:
        out = self.dist / url(lang, path).lstrip("/")
        if path.endswith("/"):
            out /= "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")

    def page(self, lang: str, path: str, *, title: str, description: str, body: str, crumbs: list[tuple[str, str]],
             jsonld: list[dict] = (), lastmod: str | None = None, og_type: str = "website",
             wide: bool = False) -> None:
        sources = self.sources.setdefault(path, {})
        if lang in sources:
            raise ValueError(f"重复页面 {lang} {path}")
        if path.startswith(("/guides/", "/watch/", "/templates/")):
            body = case_hub.connections(path, body)
        sources[lang] = dict(title=title, description=description, crumbs=crumbs, body=body, jsonld=jsonld,
                             lastmod=lastmod or self.d.updated, og_type=og_type, wide=wide)

    def render_pages(self):
        """Existing English pages are editorial translations. New pages need only a Chinese source."""
        for path, sources in self.sources.items():
            original = sources.get("zh") or sources["en"]
            self.pages.append((path, original["lastmod"]))
            parsed = {key: Body(value["body"], path) for key, value in sources.items()}
            self.titles[path] = {}
            for lang in LANGS:
                source = lang if lang in sources else "zh" if "zh" in sources else "en"
                page = sources[source]
                translate = functools.partial(self.catalog.translate, lang=lang, path=path)
                title = translate(page["title"])
                self.titles[path][lang] = title
                body = parsed[source].render(translate, lang, BASE, WRITE_URL)
                if path == "/guides/":
                    body = learning.index_headings(body, self.sources, lang, translate)
                    body = guide_search.annotate(body, lang)
                self.shell(lang, path, title=title, description=translate(page["description"]),
                           crumbs=[(translate(name), link) for name, link in page["crumbs"]],
                           body=body,
                           jsonld=structured(page["jsonld"], translate, lang, BASE),
                           og_type=page["og_type"], wide=page["wide"])

    def shell(self, lang, path, *, title, description, body, crumbs, jsonld, og_type, wide):
        def label(zh, en):
            return en if lang == "en" else self.catalog.translate(zh, lang, "/")
        alternates = "\n".join(f'<link rel="alternate" hreflang="{item["hreflang"]}" href="{abs_url(k, path)}">'
                               for k, item in LANGS.items())
        alternates += f'\n<link rel="alternate" hreflang="x-default" href="{abs_url("zh", path)}">'
        current = ' aria-current="page"'
        links = "".join(f'<a href="{url(k, path)}" hreflang="{item["hreflang"]}" lang="{item["hreflang"]}"'
                        f'{current if k == lang else ""}>{item["name"]}</a>'
                        for k, item in LANGS.items())
        switch = (f'<details class="lang-switch"><summary>{LANGS[lang]["name"]}</summary>'
                  f'<div>{links}</div></details>')
        trail = [(label("首页", "Home"), "/"), *crumbs]
        crumb_ld = {
            "@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": name, "item": abs_url(lang, p)}
                                for i, (name, p) in enumerate(trail)],
        }
        crumb_html = ""
        if crumbs:
            parts = [f'<a href="{url(lang, p)}">{e(name)}</a>' for name, p in trail[:-1]]
            parts.append(f'<span aria-current="page">{e(trail[-1][0])}</span>')
            separator = '<span aria-hidden="true">›</span>'
            crumb_html = f'<nav class="crumbs" aria-label="{e(label("当前位置", "Breadcrumb"))}">{separator.join(parts)}</nav>'
        nav = "".join(
            f'<a href="{url(lang, p)}"{current if p == path or (p != "/" and path.startswith(p)) else ""}>'
            f'{e(label(zh, en))}</a>' for p, zh, en in NAV)
        # 导航最后一个：去写剧站首页（名字见 AGENT），from=sds-nav；黄字在深色底上（字幕黄只出现在深色上）
        nav += f'<a class="nav-agent" href="{e(self.write_href(lang, "sds-nav"))}" data-write-entry="sds-nav">{AGENT["zh" if lang == "zh" else "en"]}</a>'
        if not any(x.get("@type") in ("WebSite", "CollectionPage", "Article") for x in jsonld):
            jsonld.append({"@context": "https://schema.org", "@type": "CollectionPage" if path == "/guides/" else "WebPage",
                           "name": title, "description": description, "url": abs_url(lang, path),
                           "inLanguage": LANGS[lang]["hreflang"]})
        creator = path.startswith(("/tools/", "/templates/", "/watch/"))
        extra_assets = ""
        if creator or path.startswith("/guides/"):
            extra_assets = f'<link rel="stylesheet" href="{asset("creator-library.css")}">'
        if creator and path != creator_library.HUB and not self.extract:
            section = path.split("/")[1]
            extra_assets += (f'<link rel="stylesheet" href="{asset("creator-" + section + ".css")}">'
                             f'<script defer src="{asset("creator-" + section + ".js")}"></script>')
        if "case-trail" in body or "data-share=" in body:
            extra_assets += f'<link rel="stylesheet" href="{asset("case-hub.css")}">'
        if path in (case_hub.HOME, "/guides/"):
            extra_assets += f'<link rel="stylesheet" href="{asset("learn-discovery.css")}">'
        if path in case_hub.COVERS:
            jsonld[0]["image"] = BASE + asset(f"{case_hub.COVERS[path]}-{lang.lower()}.png")
        if "data-share=" in body:
            extra_assets += f'<script defer src="{asset("case-hub.js")}"></script>'
        head_ld = "".join(ld(x) for x in [*jsonld, crumb_ld] if x)
        og_image = next((x["image"] for x in jsonld if x.get("@type") == "Article" and x.get("image")),
                        BASE + SITE["og_image"])
        cover_meta = f'''<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(title)}">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(description)}">
<meta name="twitter:image" content="{og_image}">
<meta name="twitter:image:alt" content="{e(title)}">''' if path in case_hub.COVERS else ""
        doc = f"""<!doctype html>
<html lang="{LANGS[lang]['hreflang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{abs_url(lang, path)}">
{alternates}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Awesome Short Drama Skills">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{abs_url(lang, path)}">
<meta property="og:image" content="{og_image}">
<meta property="og:locale" content="{LANGS[lang]['locale']}">
<meta name="twitter:card" content="summary_large_image">
{cover_meta}
<meta name="theme-color" content="#f1f3f4">
{VERIFY_META}<link rel="icon" href="/static/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{self.css}">
<script src="{self.language_js}" defer></script>
{self.learning_assets if path.startswith("/guides/") else ""}
{extra_assets}
{self.process_assets if path == "/guides/" else ""}
{self.frame_assets if path == "/guides/foyege-ai-film/" else ""}
{self.workshop_assets if path.startswith("/guides/") and path.split("/")[2] in (*workshops.LESSONS, workshops.CAST, learning.FIRST_FILM) else ""}
{f'<script src="{self.js}" defer></script>' if "data-write " in body else ""}
<link rel="alternate" type="application/json" href="/data.json" title="Awesome Short Drama Skills data">
{head_ld}
</head>
<body>
<header class="site-header"><div class="wrap">
<a class="brand" href="{url(lang, '/')}"><b>Awesome Short Drama Skills</b><span>{e(label('AI 短剧 · 漫剧 Skill 精选', 'Curated agent skills for AI short drama'))}</span></a>
<nav class="site-nav" aria-label="{e(label('主导航', 'Main'))}">{nav}</nav>
{switch}
</div></header>
<div class="wrap{' wide' if wide else ''}{' home-wrap' if path == '/' else ''}">
{crumb_html}
<main>
{body}
</main>
</div>
{self.footers[lang]}
</body>
</html>
"""
        if not self.extract:
            self.write(lang, path, doc)

    def footer(self, lang: str) -> str:
        wx = SITE["wechat"]
        follow = ""
        if wx["name"]:
            img = f'<img src="/static/{e(wx["qr"])}" alt="{e(wx["name"])}" loading="lazy">' if wx["qr"] else ""
            follow = (f'<div class="follow">{img}<p>{L(lang, "关注公众号", "Follow us on WeChat:")}'
                      f'「{e(wx["name"])}」{L(lang, "，每周一推送新收录的短剧 skill。", " for new short-drama skills every Monday.")}</p></div>')
        return f"""<footer class="site-footer"><div class="wrap">
{follow}
<p>{L(lang, '数据更新于', 'Data updated')} {self.d.updated} · {L(lang, '每周一自动刷新星数和更新时间', 'Stars and update dates refresh every Monday')} · <a href="{REPO_URL}">GitHub</a> · <a href="{REPO_URL}/issues/new?template=submit-skill.yml">{L(lang, '推荐项目', 'Suggest a skill')}</a> · <a href="/llms.txt">llms.txt</a> · <a href="/data.json">data.json</a></p>
<p>{L(lang, '我们写的简介、点评和分类以 CC0 发布，可自由引用；「仓库自述」和 SKILL.md 说明摘自原仓库，版权归原作者，作者希望撤下可以提 issue。「人工核对」指核对过仓库说明和分类，不代表实测过效果。', 'Our summaries, notes and categories are released under CC0. Repo descriptions and SKILL.md text are quoted from each repo and belong to their authors; authors can ask for removal via an issue. "Checked" means the README and category were reviewed by hand, not that the skill was tested.')}</p>
</div></footer>"""

    # ───────────────────────── 组件 ─────────────────────────

    def status(self, s: dict, lang: str) -> str:
        m = self.d.m(s)
        if m.get("status") == "missing":
            return f'<span class="badge warn">{L(lang, "仓库失效", "Repo missing")}</span>'
        if m.get("archived"):
            return f'<span class="badge warn">{L(lang, "已归档", "Archived")}</span>'
        if m.get("pushed_at") and (self.d.ref - dt.date.fromisoformat(m["pushed_at"])).days > STALE_DAYS:
            return f'<span class="badge">{L(lang, "超过 180 天未更新", "No updates in 180+ days")}</span>'
        return ""

    def stage_names(self, s: dict, lang: str, key: str = "short") -> list[str]:
        return [tr(st, key, lang) for k, st in self.d.taxonomy["stages"].items() if k in s["stages"]]

    def model_names(self, s: dict, lang: str) -> list[str]:
        models = tr(self.d.taxonomy, "models", lang)
        return [models[k] for k in s.get("models", [])]

    def entry(self, s: dict, lang: str) -> str:
        m = self.d.m(s)
        badges = []
        if s.get("tier") == "featured":
            badges.append(f'<span class="badge feat">{L(lang, "精选", "Featured")}</span>')
        if s["format"] != "skill":
            badges.append(f'<span class="badge">{e(L(lang, *FORMAT[s["format"]]).split("（")[0].split(" (")[0])}</span>')
        badges.append(self.status(s, lang))
        bits = [" · ".join(self.stage_names(s, lang))]
        if s.get("models"):
            bits.append(" / ".join(self.model_names(s, lang)))
        bits.append(L(lang, "更新于 ", "updated ") + (m.get("pushed_at") or "—"))
        if m.get("skill_count", 0) > 1:
            bits.append(L(lang, f"{m['skill_count']} 个 skill", f"{m['skill_count']} skills"))
        return (f'<li class="entry"><div class="entry-head"><a class="entry-name" href="{url(lang, repo_path(s))}">'
                f'{e(display_name(s))}</a><span class="stars">★ {fmt_stars(m.get("stars"))}</span>{"".join(badges)}</div>'
                f'<p class="entry-desc">{e(tr(s, "desc", lang))}</p>'
                f'<p class="entry-meta">{e(" · ".join(b for b in bits if b))}</p></li>')

    def entries(self, items, lang: str) -> str:
        return f'<ul class="entries">{"".join(self.entry(s, lang) for s in items)}</ul>'

    def item_list(self, lang: str, name: str, items: list[dict]) -> dict:
        return {"@context": "https://schema.org", "@type": "ItemList", "name": name, "numberOfItems": len(items),
                "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": abs_url(lang, repo_path(s)),
                                     "name": display_name(s)} for i, s in enumerate(items)]}

    def tiles(self, lang: str, rows: list[tuple[str, str, str]]) -> str:
        return '<ul class="tiles">' + "".join(
            f'<li><a href="{url(lang, p)}"><b>{e(t)}</b><span>{e(sub)}</span></a></li>' for p, t, sub in rows) + "</ul>"

    def names(self, items: list[dict], n: int = 3) -> list[str]:
        return [display_name(s) for s in items[:n]]

    # ───────────────────────── 页面 ─────────────────────────

    def home(self, lang: str) -> None:
        d = self.d
        n, platforms = len(d.indexed), len(d.skills) - len(d.indexed)
        models = tr(d.taxonomy, "models", lang)
        model_rows = [(f"/model/{k}/", label, L(lang, f"{len(d.in_model(k))} 个", f"{len(d.in_model(k))} skills"))
                      for k, label in models.items() if d.in_model(k)]
        featured = [s for s in d.skills if s.get("tier") == "featured"]
        groups = ""
        for k, g in d.groups.items():
            items = d.in_group(k)
            if not items:
                continue
            groups += (f'<h3 id="type-{k}"><a href="{url(lang, f"/type/{k}/")}">{e(tr(g, "label", lang))}</a>'
                       f'<span class="stars"> {len(items)}</span></h3><p class="sub">{e(tr(g, "intro", lang) or "")}</p>'
                       + self.entries(items[:5], lang)
                       + (f'<p class="section-more"><a href="{url(lang, f"/type/{k}/")}">'
                          f'{L(lang, f"查看全部 {len(items)} 个 →", f"See all {len(items)} →")}</a></p>' if len(items) > 5 else ""))
        new_html = (self.entries(d.new, lang) if d.new else
                    f'<p class="sub">{L(lang, "本周暂无新增。", "Nothing new this week.")}</p>')
        packs = "".join(
            f'<li><a href="{url(lang, "/packs/")}#pack-{i + 1}"><b>{e(tr(p, "name", lang))}</b>'
            f'<span>{e(tr(p, "goal", lang))}</span></a></li>' for i, p in enumerate(d.packs))
        stage_tags = "".join(f'<a class="chip" href="{url(lang, f"/stage/{k}/")}" title="{e(tr(st, "label", lang))}">{e(tr(st, "short", lang))}</a>'
                             for k, st in d.taxonomy["stages"].items() if d.in_stage(k))
        intro = f"""<div class="hero-intro">
<p class="lead">{L(lang,
    f'给千问、豆包、龙虾（OpenClaw）、WorkBuddy、Claude Code、Codex 等智能体用的短剧 skill（技能包）目录：从小说改编、分集剧本、钩子和付费卡点，到分镜、角色资产和 Seedance / 可灵 / MiniMax 视频提示词。收录 {n} 个 skill 项目和 {platforms} 个开源平台，按创作阶段和视频模型整理。',
    f'A curated directory of agent skills for AI short drama (micro drama, vertical drama) and AI manju, for Claude Code, Codex, OpenClaw and Chinese agents such as Qwen, Doubao and WorkBuddy: novel adaptation, episode scripts, hooks and paywall points, storyboards, character assets and prompts for Seedance, Kling and MiniMax. {n} skill projects and {platforms} open-source platforms, organized by production stage and video model.')}</p>
<p class="sub">{L(lang, f'每个项目都人工核对过仓库说明和分类；看过但没收的项目有 {len(d.ignored)} 个，都写了原因。数据更新于 {d.updated}。',
    f'Every entry was checked by hand against its README; {len(d.ignored)} more projects were reviewed and declined, each with a reason. Data updated {d.updated}.')}</p>
</div>
<nav class="hero-stages" id="by-stage" aria-label="{L(lang, '按创作阶段找', 'By production stage')}"><span class="label">{L(lang, '按阶段找', 'By stage')}</span>{stage_tags}</nav>"""
        directory = f"""<div class="note"><p>{L(lang, '「人工核对」不等于实测过效果。安装前请先读一遍 skill 的 SKILL.md，带脚本的 skill 会在你的电脑上执行代码。', '"Checked" does not mean tested. Read a skill’s SKILL.md before installing; skills that ship scripts run code on your machine.')} <a href="{url(lang, '/guides/install/')}">{L(lang, '怎么安装 →', 'How to install →')}</a></p></div>

<h2 id="by-model">{L(lang, '按视频模型找', 'By video model')}</h2>
{self.tiles(lang, model_rows)}
<h2 id="packs">{L(lang, '推荐组合', 'Suggested stacks')}</h2>
<p class="sub">{L(lang, '按目标搭配好的几个项目。初版依据仓库说明搭配，尚未实测。', 'Projects that work together toward one goal. A first pass based on each README; not yet tested.')}</p>
<ul class="tiles">{packs}</ul>
<h2 id="featured">{L(lang, '精选', 'Featured')}</h2>
{self.entries(featured, lang)}
<h2 id="new">{L(lang, '本周新增', 'New this week')}</h2>
{new_html}
<h2 id="by-type">{L(lang, '按类型', 'By type')}</h2>
{groups}
"""
        if lang == "zh":
            box = self.write_box(
                lang, "sds-home", "不想装？写一句话，两个 skill 加官方写法各写一份方案",
                "长剧从第一轮实测胜出的 zenstory、山音、jtydhr88 里抽两个，加一份不带 skill 的官方写法；你盲着挑，挑完才揭晓哪份是谁写的。",
                more=self.material_door(lang), fine=FREE[lang] + "。")
            body = f"""
<section class="hero">
{self.h1(lang, 'AI 短剧 · 漫剧 Skill 精选')}
{intro}
{box}
</section>
{directory}"""
        else:
            # 英文首页上半截是 dramawriter 的落地页，原来的目录整段接在下面，一样不少（原来的大标题降成 h2）
            body = f"""{self.landing()}
<section class="directory">
<h2 class="dir-title" id="skills">AI Short Drama Skills</h2>
{intro}
</section>
{directory}"""
        title = L(lang, f"AI 短剧 Skill 精选：{n} 个短剧、漫剧技能包（千问、豆包、龙虾、Claude Code 可用）",
                  f"AI Short Drama Skills: write a vertical short drama from one sentence, or browse {n} curated agent skills")
        desc = L(lang, f"收录 {n} 个 AI 短剧 / 漫剧 skill：小说改编、分集剧本、分镜、角色资产、Seedance / 可灵 / MiniMax 视频提示词，按创作阶段和视频模型整理，千问、豆包、龙虾、Claude Code 等智能体都能装，每周更新。",
                 f"Write one sentence and two skills from this list plus the official way each pitch a vertical short drama; read unedited sample scripts. "
                 f"Plus {n} curated agent skills for AI short drama and manju, organized by stage and video model, for Claude Code, Codex, OpenClaw, Qwen and Doubao, updated weekly.")
        website = {"@context": "https://schema.org", "@type": "WebSite", "name": "Awesome Short Drama Skills",
                   "alternateName": L(lang, "AI 短剧 Skill 精选", "AI Short Drama Skills"), "url": abs_url(lang, "/"),
                   "inLanguage": LANGS[lang]["hreflang"], "description": desc, "publisher": publisher(),
                   "sameAs": [REPO_URL]}
        intro_links = (f'<aside class="learn-start"><a href="{url(lang, "/guides/")}">'
                       f'<b>{L(lang, "学习中心", "Learning center")} →</b>'
                       f'<span>{L(lang, "从第一场戏开始，照着例子写剧本、拆分镜，或先看模型盲测。", "Write your first scene, plan your shots or compare models in blind tests.")}</span></a></aside>')
        if learning.FIRST_FILM in learning.contents()[0]:
            feature = "《哈利·波特》女版马尔福 · AI 影片拆解"
            intro_links = intro_links.removesuffix("</aside>") + (
                f'<a class="learn-feature" href="{url(lang, learning.guide_url(learning.FIRST_FILM))}">{feature} →</a></aside>')
        intro_links = intro_links.removesuffix("</aside>") + (
            f'<a class="learn-feature" href="{url(lang, "/tools/")}">{L(lang, "免费创作工具", "Free production tools")} →</a></aside>')
        body = body.replace('<div class="hero-intro">', intro_links + '<div class="hero-intro">', 1)
        if lang == "zh" and d.samples:
            cards = "".join(f'<li><a href="/samples/{e(s["slug"])}/" lang="en" translate="no">{e(s["title"])}</a></li>'
                            for s in d.samples)
            body += f'<h2 id="samples">英文样稿原文</h2><ul>{cards}</ul>'
        self.page(lang, "/", title=title, description=desc, body=body, crumbs=[],
                  jsonld=[website, self.item_list(lang, L(lang, "精选", "Featured"), featured)])

    def landing(self) -> str:
        """英文首页的上半截：一句话的输入框、样稿、怎么收费、谁做的。
        收费的话照抄 dramawriter 网站的英文文案（它的 app/copy/en.json：home.title、pricing.free.*、pricing.pack.*、
        credits.packName、credits.packEnough；价格是它的 CREDIT_PACK），那边改了这里跟着改，不在这里另写许诺。"""
        d = self.d
        writers = [d.by_repo[r.lower()] for r in ("zenstory-ai/drama-skills", "Shanyin-ai/shanyin-screenwriting-master",
                                                  "jtydhr88/screenwriting-skills") if r.lower() in d.by_repo]
        writer_links = join("en", (f'<a href="{url("en", repo_path(s))}">{e(display_name(s))}</a>' for s in writers))
        box = self.write_box("en", "sds-en-home", "Try it with one sentence", "No sign-in needed, 3 a day.",
                             more=self.material_door("en"))
        cards = "".join(
            f'<li><a href="{url("en", "/samples/" + s["slug"] + "/")}">'
            f'<span class="sample-meta">{e(s["genre"])} · {e(s["skill"])}{" · " + e(s["model"]) if s.get("model") else ""}</span>'
            f'<b>{e(s["title"])}</b>'
            f'<span class="sample-idea">“{e(s["idea"])}”</span>'
            f'<span class="sample-go">Read episodes 1–{s["shown"]} of {s["total"]} →</span></a></li>' for s in d.samples)
        samples = (f'<section class="landing-part" aria-labelledby="samples"><h2 id="samples">Read what it writes</h2>'
                   f'<p class="sub">Each one started from the sentence on its card. The writing is the site\'s, word for word; we did not edit it.</p>'
                   f'<ul class="samples">{cards}</ul></section>') if d.samples else ""
        return f"""
<section class="hero landing">
{self.h1("en", "One sentence becomes a vertical short drama")}
<div class="hero-intro">
<p class="lead">Write one sentence. Two skills from this list and the official way each pitch it as a vertical short drama; you pick one blind, and the one you pick goes on to a full script, episode by episode.</p>
<p class="sub">For a 30-to-80-episode drama the two skills are drawn from three winners of our <a href="{url("en", "/evals/")}">first test round</a>: {writer_links}. The official way uses no skill. You choose first, then we tell you which wrote which.</p>
</div>
{box}
</section>
{samples}
<section class="landing-part" aria-labelledby="pricing">
<h2 id="pricing">Pricing</h2>
<p class="sub">Pitches, outline episodes 1–5 and the script of episode 1 are free; the rest uses credits as it's written.</p>
<div class="prices">
<div class="price"><p class="label">Free</p><p class="amount">$0</p><p>The free part: 3 pitch rounds a day; for the one you pick, outline episodes 1–5 and the script of episode 1.</p></div>
<div class="price"><p class="label">1,000-credit pack</p><p class="amount">$9.99</p><p>How many credits a drama takes depends on the model you choose.</p><p>You pay for what's written: nothing for a failed step, nothing if you stop before the first word.</p><p>One-time payment, no renewal. US dollars, by card or Alipay.</p></div>
</div>
</section>
<section class="landing-part" aria-labelledby="who">
<h2 id="who">Who makes it</h2>
<p>The {AGENT['en']} above is this site's own: it runs skills from this list online for you. You write one sentence; two script-writing skills from this list and the official way each write a pitch. It has no effect on what gets listed or how it ranks, and we do not write creative skills of our own, so none of our own projects are in the tests or the rankings. <a href="{url("en", "/about/")}">About this list →</a></p>
</section>
"""

    def sample(self, s: dict) -> None:
        """一部样稿一页，只把剧本保留英文：开头几集剧本原样放，页头写明是 AI 写的、哪个 skill、没改；页尾一个输入框。"""
        path = f"/samples/{s['slug']}/"
        listed = self.d.by_repo.get(s["skill"].lower())
        repo_link = f'<a href="https://github.com/{e(s["skill"])}">{e(s["skill"])}</a>'
        model = s.get("model")
        facts = [("Started from", f'<span translate="no" lang="en">“{e(s["idea"])}”</span>'), ("Genre", e(s["genre"])),
                 ("Episodes", f"1–{s['shown']} of {s['total']}"), ("Written", e(s["written"]))]
        if model:
            facts.insert(2, ("Model", e(model)))
        if listed:
            facts.append(("The skill in this list", f'<a href="{url("en", repo_path(listed))}">{e(display_name(listed))}</a>'))
        box = self.write_box(
            "en", f"sds-en-sample-{s['slug']}", "Write your own from one sentence",
            f"Two skills from this list and the official way each pitch it; you pick blind, then see who wrote which. "
            f"{FREE['en']}.")
        body = (f'<article class="sample">{self.h1("en", s["title"], ours=False)}'
                f'<p class="sample-stamp">First {s["shown"]} episodes. Written by AI with {repo_link}{" and " + e(model) if model else ""}, on this site\'s {AGENT["en"]}. Unedited.</p>'
                f'<dl class="facts">{"".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)}</dl>'
                f'<div class="script" translate="no" lang="en">{script_html(s["script"])}</div>'
                f'<p class="sample-end">That is the first {s["shown"]} of {s["total"]} episodes. The rest are not published here.</p>'
                f'{box}</article>')
        desc = (f"The first {s['shown']} episodes of a {s['genre'].lower()} vertical short drama script, written by AI with the "
                f"{s['skill']} skill{' and ' + model if model else ''} from one sentence: “{s['idea']}” Unedited.")
        work = {"@context": "https://schema.org", "@type": "CreativeWork", "name": s["title"], "genre": s["genre"],
                "inLanguage": "en", "dateCreated": s["written"], "description": desc, "url": abs_url("en", path),
                "publisher": publisher()}
        self.page("en", path, title=f"{s['title']}: a {s['genre'].lower()} vertical short drama script by AI (episodes 1–{s['shown']})",
                  description=desc, body=body, crumbs=[(s["title"], path)], jsonld=[work], lastmod=s["written"],
                  og_type="article")

    def stage_index(self, lang: str) -> None:
        d = self.d
        rows = [(f"/stage/{k}/", tr(st, "label", lang), L(lang, f"{len(d.in_stage(k))} 个", f"{len(d.in_stage(k))} skills"))
                for k, st in d.taxonomy["stages"].items() if d.in_stage(k)]
        body = (self.h1(lang, L(lang, "按创作阶段找短剧 skill", "Short drama skills by production stage"))
                + f'<p class="lead">{L(lang, "短剧从选题到出片分九个阶段。卡在哪一步，就从哪一步进去找。", "Short drama production runs through nine stages, from topic to finished video. Start from the step you are stuck on.")}</p>'
                + self.tiles(lang, rows))
        self.page(lang, "/stage/", title=L(lang, "按创作阶段找 AI 短剧 Skill", "AI short drama skills by production stage"),
                  description=L(lang, "从选题、改编、人物、集纲、剧本、审稿、分镜、提示词到出片，按阶段查找 AI 短剧 skill。",
                                "Find AI short drama skills by stage: topic, adaptation, characters, episode outlines, script, review, storyboard, prompts and production."),
                  body=body, crumbs=[(L(lang, "按阶段", "By stage"), "/stage/")])

    def stage(self, lang: str, key: str, st: dict) -> None:
        d = self.d
        items = d.in_stage(key)
        if not items:
            return
        focused = [s for s in items if len(s["stages"]) <= SPECIALIST_MAX]
        broad = [s for s in items if len(s["stages"]) > SPECIALIST_MAX]
        label, short = tr(st, "label", lang), tr(st, "short", lang)
        top = join(lang, self.names(items))
        lead = L(lang,
                 f"目前收录 {len(items)} 个能帮你做「{label}」的 skill：专项 {len(focused)} 个（只覆盖 {SPECIALIST_MAX} 个以内的阶段），综合 {len(broad)} 个（全流程或多环节）。星数最高的是 {top}。数据更新于 {d.updated}。",
                 f"{len(items)} skills help with {label}: {len(focused)} focused (covering at most {SPECIALIST_MAX} stages) and {len(broad)} broad (full pipelines or several steps). Most starred: {top}. Data updated {d.updated}.")
        sections = ""
        for name, group in ((L(lang, "专项", "Focused"), focused), (L(lang, "综合", "Broad"), broad)):
            if group:
                sections += f"<h2>{name}（{len(group)}）</h2>" if lang == "zh" else f"<h2>{name} ({len(group)})</h2>"
                sections += self.entries(group, lang)
        bar = self.write_bar(lang, f"sds-stage-{key}") if key in WRITE_STAGES else ""
        door = self.video_door(lang) if key in VIDEO_STAGES else ""
        body = (self.h1(lang, L(lang, f'短剧{short} Skill：{label}', f'Short drama {short.lower()} skills: {label}'))
                + f'<p class="lead">{e(lead)}</p>{door}{learning.related_reading(learning.STAGE_READING.get(key))}{sections}{bar}')
        title = L(lang, f"短剧{short} Skill 推荐：{len(items)} 个能做{label}的 Claude Code / Codex skill",
                  f"Short drama {short.lower()} skills: {len(items)} agent skills for {label}")
        desc = L(lang, f"{len(items)} 个 AI 短剧 / 漫剧{label} skill，按专项和综合分组、按星数排序，包括 {top}。",
                 f"{len(items)} AI short drama skills for {label}, grouped as focused or broad and sorted by stars, including {top}.")
        self.page(lang, f"/stage/{key}/", title=title, description=desc, body=body,
                  crumbs=[(L(lang, "按阶段", "By stage"), "/stage/"), (label, f"/stage/{key}/")],
                  jsonld=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
                           "url": abs_url(lang, f"/stage/{key}/"), "inLanguage": LANGS[lang]["hreflang"],
                           "dateModified": d.updated}, self.item_list(lang, title, items)])

    def model_index(self, lang: str) -> None:
        d = self.d
        models = tr(d.taxonomy, "models", lang)
        rows = [(f"/model/{k}/", label, L(lang, f"{len(d.in_model(k))} 个", f"{len(d.in_model(k))} skills"))
                for k, label in models.items() if d.in_model(k)]
        body = (self.h1(lang, L(lang, "按视频模型找短剧 skill", "Short drama skills by video model"))
                + f'<p class="lead">{L(lang, "提示词的写法跟模型绑定：给 Seedance 写的提示词，换到可灵上未必好用。这里只收仓库说明里明确写了适配哪个模型的项目。", "Prompt syntax is tied to the model: a prompt written for Seedance may not work in Kling. Only projects whose README names a model are listed.")}</p>'
                + self.video_door(lang) + self.tiles(lang, rows)
                + learning.related_reading(("image-to-video", "grok-image-to-video", "runway-image-to-video")))
        self.page(lang, "/model/", title=L(lang, "按视频模型找 AI 短剧 Skill：Seedance、可灵、MiniMax H3", "AI short drama skills by video model: Seedance, Kling, MiniMax H3"),
                  description=L(lang, "按适配的图像 / 视频模型查找 AI 短剧 skill：Seedance / 即梦、MiniMax H3、可灵、通义万相、ComfyUI、Nano Banana、Veo、Sora。",
                                "Find AI short drama skills by the image or video model they target: Seedance / Jimeng, MiniMax H3, Kling, Wan, ComfyUI, Nano Banana, Veo, Sora."),
                  body=body, crumbs=[(L(lang, "按视频模型", "By video model"), "/model/")])

    def model(self, lang: str, key: str, label: str) -> None:
        d = self.d
        items = d.in_model(key)
        if not items:
            return
        top = join(lang, self.names(items))
        lead = L(lang,
                 f"目前收录 {len(items)} 个在仓库说明里写明适配 {label} 的短剧 skill，覆盖分镜、视频提示词和出片。星数最高的是 {top}。数据更新于 {d.updated}。",
                 f"{len(items)} short drama skills say in their README that they target {label}, covering storyboards, video prompts and production. Most starred: {top}. Data updated {d.updated}.")
        body = (self.h1(lang, L(lang, f'{label} 短剧 Skill', f'{label} skills for AI short drama')) + f'<p class="lead">{e(lead)}</p>'
                + (f'<p><a href="{url(lang, learning.guide_url(workshops.CATALOG[key]))}">'
                   f'{L(lang, "用这款模型做图生视频", "Animate a still with this model")} →</a></p>'
                   if key in workshops.CATALOG else "")
                + (learning.related_reading(("what-is-seedance", "seedance-multi-shot-tested")) if key == "seedance" else "")
                + self.video_door(lang, key, "" if key in VIDEO_TARGETS else label)
                + f'<div id="model-skills">{self.entries(items, lang)}</div>')
        title = L(lang, f"{label} 短剧 Skill：{len(items)} 个适配 {label} 的分镜和提示词 skill",
                  f"{label} skills for AI short drama: {len(items)} storyboard and prompt skills")
        desc = L(lang, f"{len(items)} 个适配 {label} 的 AI 短剧 / 漫剧 skill，包括 {top}，按星数排序。",
                 f"{len(items)} AI short drama and manju skills that target {label}, including {top}, sorted by stars.")
        self.page(lang, f"/model/{key}/", title=title, description=desc, body=body,
                  crumbs=[(L(lang, "按视频模型", "By video model"), "/model/"), (label, f"/model/{key}/")],
                  jsonld=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
                           "url": abs_url(lang, f"/model/{key}/"), "inLanguage": LANGS[lang]["hreflang"],
                           "dateModified": d.updated}, self.item_list(lang, title, items)])

    def type_index(self, lang: str) -> None:
        d = self.d
        rows = [(f"/type/{k}/", tr(g, "label", lang), L(lang, f"{len(d.in_group(k))} 个", f"{len(d.in_group(k))} projects"))
                for k, g in d.groups.items() if d.in_group(k)]
        body = (self.h1(lang, L(lang, "按类型找短剧 skill", "Short drama skills by type"))
                + f'<p class="lead">{L(lang, "每个项目只归入一个类型：全流程、编剧、分镜和视觉、上游拆解、编剧基本功、去 AI 味，另附可自行部署的开源平台。", "Each project belongs to exactly one type: full pipelines, screenwriting, storyboards and visuals, upstream breakdown, fundamentals, de-AI, plus self-hostable open-source platforms.")}</p>'
                + self.tiles(lang, rows)
                + learning.related_reading(("what-is-an-agent", "what-is-an-agent-skill", "what-is-a-short-drama-skill")))
        self.page(lang, "/type/", title=L(lang, "按类型找 AI 短剧 Skill", "AI short drama skills by type"),
                  description=L(lang, "全流程、编剧、分镜与视频提示词、IP 评估、编剧基本功、去 AI 味和开源平台，按类型浏览全部 AI 短剧 skill。",
                                "Browse every AI short drama skill by type: full pipelines, screenwriting, storyboards and prompts, IP evaluation, fundamentals, de-AI and open-source platforms."),
                  body=body, crumbs=[(L(lang, "按类型", "By type"), "/type/")])

    def type_page(self, lang: str, key: str, g: dict) -> None:
        d = self.d
        items = d.in_group(key)
        if not items:
            return
        label = tr(g, "label", lang)
        cmds = [(display_name(s), install_cmd(s)) for s in items if install_cmd(s)]
        install = ""
        if cmds:
            lines = [L(lang, "# 默认命令基于 skills CLI，未逐个验证，以各仓库 README 为准",
                       "# Default commands use the skills CLI and were not verified one by one; follow each repo's README")]
            for name, cmd in cmds:
                lines += [f"# {name}", cmd]
            install = f'<h2>{L(lang, "安装命令", "Install commands")}</h2><pre><code>{e(chr(10).join(lines))}</code></pre>'
        top = join(lang, self.names(by_stars(items, d.meta)))
        body = (self.h1(lang, label) + f'<p class="lead">{e(tr(g, "intro", lang) or "")}</p>'
                f'<p class="sub">{e(L(lang, f"共 {len(items)} 个，精选在前、其余按星数排序。星数最高的是 {top}。", f"{len(items)} projects, featured first, then by stars. Most starred: {top}."))}</p>'
                + (self.video_door(lang) if key in VIDEO_GROUPS else "") + self.entries(items, lang) + install)
        title = L(lang, f"{label}｜AI 短剧 Skill（{len(items)} 个）", f"{label} | AI short drama skills ({len(items)})")
        desc = L(lang, f"{tr(g, 'intro', lang) or label} 共 {len(items)} 个，包括 {top}。",
                 f"{tr(g, 'intro', lang) or label} {len(items)} projects, including {top}.")
        self.page(lang, f"/type/{key}/", title=title, description=desc, body=body,
                  crumbs=[(L(lang, "按类型", "By type"), "/type/"), (label, f"/type/{key}/")],
                  jsonld=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
                           "url": abs_url(lang, f"/type/{key}/"), "inLanguage": LANGS[lang]["hreflang"],
                           "dateModified": d.updated}, self.item_list(lang, title, items)])

    def packs(self, lang: str) -> None:
        d = self.d
        out = ""
        for i, p in enumerate(d.packs):
            members = [d.by_repo[r.lower()] for r in p["repos"]]
            chain = " → ".join(f'<a href="{url(lang, repo_path(s))}">{e(display_name(s))}</a>' for s in members)
            out += (f'<section class="pack" id="pack-{i + 1}"><h3>{e(tr(p, "name", lang))}</h3>'
                    f'<p class="sub">{e(tr(p, "goal", lang))}</p><p class="chain">{chain}</p>'
                    f'<p>{e(tr(p, "why", lang))}</p></section>')
        body = (self.h1(lang, L(lang, "短剧 skill 推荐组合", "Suggested short drama skill stacks"))
                + f'<p class="lead">{L(lang, "一个 skill 很少能包办全部。这里按目标给出几个可以搭配使用的项目，前一个的产出交给后一个。", "One skill rarely covers everything. Each stack chains a few projects toward one goal, passing one output to the next.")}</p>'
                + self.video_door(lang) +
                f'<div class="note"><p>{L(lang, "初版组合依据仓库说明搭配，尚未实测；实测完成后会更新，见", "These stacks are a first pass based on each README and have not been tested yet. They will be updated after testing; see")} <a href="{url(lang, "/evals/")}">{L(lang, "实测", "Tests")}</a>{L(lang, "。", ".")}</p></div>{out}')
        self.page(lang, "/packs/", title=L(lang, "AI 短剧 Skill 推荐组合：小说改编、爆款剧本、Seedance 出片、漫剧连载", "Suggested AI short drama skill stacks: adaptation, hit scripts, Seedance, manju serials"),
                  description=L(lang, "按目标搭配好的 AI 短剧 skill 组合：小说改编短剧、原创红果 / 抖音剧本、用 Seedance 出片、漫剧长线连载。",
                                "AI short drama skill stacks by goal: adapting a novel, original Hongguo / Douyin scripts, rendering with Seedance, long-running manju serials."),
                  body=body, crumbs=[(L(lang, "推荐组合", "Stacks"), "/packs/")])

    def repo(self, lang: str, s: dict) -> None:
        d = self.d
        m = d.m(s)
        name = display_name(s)
        owner = s["repo"].split("/")[0]
        desc = tr(s, "desc", lang)
        group = d.groups[s["group"]]
        stages = self.stage_names(s, lang, "label")
        models = self.model_names(s, lang)
        agents = [d.taxonomy["agents"].get(a, a) for a in s.get("agents", [])]
        fmt = L(lang, *FORMAT[s["format"]])
        stars = fmt_stars(m.get("stars"))

        # 开头一段直接回答「这是什么」，方便搜索和 AI 摘要引用
        short = self.stage_names(s, lang)
        kind = L(lang, *KIND[s["format"]])
        if lang == "zh":
            summary = f"{name} 是 GitHub 上 {owner} 的 {kind} 项目：{desc}。覆盖{join(lang, short)}阶段"
            summary += f"，提示词适配 {join(lang, models)}" if models else ""
            summary += f"，仓库写明支持 {join(lang, agents)}" if agents else ""
            summary += f"。目前 {stars} 星，最近更新于 {m.get('pushed_at') or '—'}"
            summary += f"，许可证 {m['license']}。" if m.get("license") else "，仓库未声明许可证。"
        else:
            article = "an" if kind[0] in "aeio" else "a"
            summary = f"{name} is {article} {kind} project by {owner} on GitHub: {desc.rstrip('.')}. It covers {join(lang, [x.lower() for x in short])}"
            summary += f", with prompts for {join(lang, models)}" if models else ""
            summary += f", and its README says it works with {join(lang, agents)}" if agents else ""
            summary += f". {stars} stars, last updated {m.get('pushed_at') or '—'}"
            summary += f", {m['license']} license." if m.get("license") else ", no license declared."

        group_path = f"/type/{s['group']}/"
        facts = [
            (L(lang, "类型", "Type"), f'<a href="{url(lang, group_path)}">{e(tr(group, "label", lang))}</a>'),
            (L(lang, "创作阶段", "Stages"), " · ".join(
                f'<a href="{url(lang, f"/stage/{k}/")}">{e(tr(st, "short", lang))}</a>'
                for k, st in d.taxonomy["stages"].items() if k in s["stages"])),
        ]
        if models:
            facts.append((L(lang, "视频模型", "Video models"), " · ".join(
                f'<a href="{url(lang, f"/model/{k}/")}">{e(tr(d.taxonomy, "models", lang)[k])}</a>' for k in s["models"])))
        if agents:
            facts.append((L(lang, "支持的 agent", "Agents"), e(" · ".join(agents))))
        facts += [
            (L(lang, "形式", "Format"), e(fmt)),
            (L(lang, "正文语言", "Language"), e(L(lang, *LANG_NAME[s["lang"]]))),
            (L(lang, "GitHub 星数", "GitHub stars"), f"★ {stars}"),
            (L(lang, "最近更新", "Last updated"), e(m.get("pushed_at") or "—") + " " + self.status(s, lang)),
            (L(lang, "许可证", "License"), e(m.get("license") or L(lang, "未声明", "None declared"))),
        ]
        if total := d.index.get(s["repo"], {}).get("total"):  # 应用里和短剧无关的 SKILL.md 不算
            facts.append((L(lang, "SKILL.md 数量", "SKILL.md files"), str(total)))
        if s.get("checked"):
            facts.append((L(lang, "人工核对", "Checked by hand"), e(str(s["checked"]))))
        facts_html = '<dl class="facts">' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts) + "</dl>"

        note = f'<div class="note"><p>{e(tr(s, "note", lang))}</p></div>' if s.get("note") else ""
        ov = d.overviews.get(s["repo"], {})
        overview = f'<h2>{L(lang, "编者说明", "Editor’s notes")}</h2><p>{e(ov[lang])}</p>' if ov.get(lang) else ""
        gh_desc, translated = d.quote(m.get("description", ""), lang)
        about = (f'<h2>{L(lang, "仓库自述", "In the author’s words")}</h2><blockquote><p>{e(gh_desc)}</p></blockquote>'
                 + ('<p class="sub">Translated from the Chinese original.</p>' if translated else "")
                 if gh_desc else "")

        idx = d.index.get(s["repo"], {})
        skill_html = ""
        if idx.get("skills"):
            branch = idx.get("branch", "main")
            lis = "".join(
                f'<li><b><a href="https://github.com/{e(s["repo"])}/blob/{e(branch)}/{e(k["path"])}">{e(k["name"])}</a></b>'
                + (f'<p>{e(desc)}</p>' if (desc := d.quote(k["description"], lang)[0]) else "") + "</li>"
                for k in idx["skills"])
            more = idx["total"] - len(idx["skills"])
            more_html = f'<p class="sub">{L(lang, f"另有 {more} 个未列出。", f"{more} more not listed.")}</p>' if more > 0 else ""
            skill_title = L(lang, f"仓库里的 skill（{idx['total']} 个）", f"Skills in this repo ({idx['total']})")
            skill_html = (f'<h2>{skill_title}</h2>'
                          f'<p class="sub">{L(lang, "名字和说明取自各 SKILL.md 的 frontmatter。", "Names and descriptions come from each SKILL.md frontmatter; Chinese descriptions are shown in our English translation.")}</p>'
                          f'<ul class="skill-list">{lis}</ul>{more_html}')

        cmd = install_cmd(s)
        install = ""
        if cmd:
            lines = [cmd]
            if idx.get("total", 0) > 1 and not s.get("install"):
                first = idx["skills"][0]["name"]
                lines += ["", L(lang, "# 只装其中一个 skill", "# install a single skill"), f"{cmd} --skill {first}"]
            if not s.get("install"):
                lines += ["", L(lang, "# 指定 agent（claude-code / codex / cursor / opencode / gemini-cli / openclaw）",
                                "# pick agents (claude-code / codex / cursor / opencode / gemini-cli / openclaw)"),
                          f"{cmd} -a claude-code -a codex"]
            install = (f'<h2>{L(lang, "安装", "Install")}</h2><pre><code>{e(chr(10).join(lines))}</code></pre>'
                       f'<p class="sub">{L(lang, "默认命令基于", "Default commands use the")} <a href="https://github.com/vercel-labs/skills">skills CLI</a>'
                       f'{L(lang, "，未逐个验证，以仓库 README 为准。安装前先读一遍 SKILL.md。", " and were not verified one by one; follow the repo README. Read SKILL.md before installing.")}'
                       f' <a href="{url(lang, "/guides/install/")}">{L(lang, "安装指南 →", "Install guide →")}</a></p>')
        elif s["format"] == "prompts":
            install = (f'<h2>{L(lang, "怎么用", "How to use")}</h2><p>{L(lang, "这是提示词文件，不是标准 skill，不能用 skills CLI 安装。按仓库 README 把提示词复制进对话或项目使用。", "These are prompt files, not a standard skill, so the skills CLI cannot install them. Copy the prompts into your chat or project as the README describes.")}</p>')

        in_packs = [(i, p) for i, p in enumerate(d.packs) if s["repo"].lower() in {r.lower() for r in p["repos"]}]
        packs_html = ""
        if in_packs:
            packs_html = (f'<h2>{L(lang, "出现在这些推荐组合里", "Part of these stacks")}</h2><ul>'
                          + "".join(f'<li><a href="{url(lang, "/packs/")}#pack-{i + 1}">{e(tr(p, "name", lang))}</a>：{e(tr(p, "goal", lang))}</li>'
                                    if lang == "zh" else
                                    f'<li><a href="{url(lang, "/packs/")}#pack-{i + 1}">{e(tr(p, "name", lang))}</a>: {e(tr(p, "goal", lang))}</li>'
                                    for i, p in in_packs) + "</ul>")

        tested = ""
        rounds = d.evaluated.get(s["repo"].lower(), [])
        if rounds:
            tested = (f'<h2>{L(lang, "实测", "Tested")}</h2>'
                      + "".join(self.tested_round(d, s, run, lang) for run in rounds))
        mine = set(s["stages"])

        peers = [x for x in d.skills if x is not s and x["group"] == s["group"]]
        peers.sort(key=lambda x: (-len(mine & set(x["stages"])) / len(mine | set(x["stages"])), -d.stars(x)))
        alt = (f'<h2>{L(lang, "同类项目", "Similar projects")}</h2>{self.entries(peers[:5], lang)}' if peers else "")

        issue = f"{REPO_URL}/issues/new?title=" + urllib.parse.quote(f"[更正] {s['repo']}")
        # 第一屏的门（T196）：写剧站在用的三个 skill，原来那个框挪到标题下；分镜一步用的 shuohao，照实说一句加看分镜；
        # WANT 里还没接上的，照实说没接、想用就点；别的漫剧、视频类 skill，贴剧本出分镜。都不是的（写作类）页底照旧一条。
        top = door = entry = ""
        if s["repo"] in WRITERS:
            top = self.write_box(
                lang, f"sds-writer-{s['repo'].split('/')[0].lower()}",
                L(lang, "不装也能用：让这个 skill 写你的点子", "No install needed: have this skill pitch your idea"),
                L(lang, f"写一句话，用 {name} 写三份方案，你盲着挑一份。",
                  f"Write one sentence; {name} writes three pitches and you pick one blind."),
                skill=s["repo"])
        elif s["repo"] == STORYBOARD_SKILL:
            sample = self.write_href(lang, "sds-sample-shuohao", "sample/storyboard")
            intro = L(lang, f"{AGENT['zh']}的分镜一步，用的就是这个仓库里的 novel-storyboard。",
                      f"The {AGENT['en']}'s storyboard step uses novel-storyboard from this repo.")
            door = (f'<p class="write-line">{e(intro)}'
                    f' <a href="{e(sample)}">{L(lang, "看分镜节选 ↗", "View a storyboard excerpt ↗")}</a>'
                    f'{L(lang, "：剧本是另一个 skill 写的，分镜这一步用的就是它。", ": another skill wrote the script; the storyboard step is this one.")}</p>'
                    + self.video_door(lang, self.video_key(s.get("models", []))))
        elif s["repo"] in WANT:
            door = self.want_door(lang, s)
        elif self.is_video(s):
            door = self.video_door(lang, self.video_key(s.get("models", [])))
        if s["repo"] not in WRITERS and s["group"] in WRITE_GROUPS and set(s["stages"]) & set(WRITE_STAGES):
            entry = self.write_bar(lang, "sds-skill")
        # 门紧挨标题下：开头那段摘要很长，放在它后面手机上就掉出第一屏了
        body = f"""{self.h1(lang, name, ours=False)}
<p class="sub">{e(s['repo'])}</p>
{top}{door}
<p class="lead">{e(summary)}</p>
{note}
{overview}
{learning.related_reading(learning.SKILL_READING.get(s["repo"].lower()))}
{facts_html}
<div class="actions"><a class="btn primary" href="https://github.com/{e(s['repo'])}">{L(lang, '在 GitHub 查看', 'View on GitHub')}</a><a class="btn" href="{issue}">{L(lang, '信息有误？提交更正', 'Report an error')}</a></div>
{about}
{tested}
{skill_html}
{install}
{packs_html}
{alt}
{entry}
"""
        title = L(lang, f"{name}：{clip(desc, 40)}｜AI 短剧 Skill", f"{name}: {clip(desc, 70)} | AI Short Drama Skills")
        meta_desc = clip(summary, 150 if lang == "zh" else 300)
        if lang == "zh":
            # 同一项目名、介绍和数字出现在标题、摘要和正文里，只翻一次。
            template = "{0} 是 GitHub 上 {1} 的 {2} 项目。{3}。覆盖{4}阶段"
            args = [name, owner, kind, desc, "、".join(short)]
            for value, label in [(models, "，提示词适配"), (agents, "，仓库写明支持")]:
                if value:
                    template += label + "{" + str(len(args)) + "}"
                    args.append("、".join(value))
            template += "。目前 {" + str(len(args)) + "} 星，最近更新于 {" + str(len(args) + 1) + "}"
            args.extend([stars, m.get("pushed_at") or "—"])
            if m.get("license"):
                template += "，许可证 {" + str(len(args)) + "}。"
                args.append(m["license"])
            else:
                template += "，仓库未声明许可证。"
            self.catalog.templates[summary] = self.catalog.templates[meta_desc] = (template, args)
            self.catalog.templates[title] = ("{0}：{1}｜AI 短剧 Skill", [name, desc])
        code_ld = {
            "@context": "https://schema.org", "@type": "SoftwareSourceCode", "name": name, "description": desc,
            "codeRepository": f"https://github.com/{s['repo']}", "url": abs_url(lang, repo_path(s)),
            "keywords": [*stages, *models, L(lang, "AI 短剧", "AI short drama"), "agent skill"],
            "inLanguage": LANGS[lang]["hreflang"],
        }
        if m.get("license"):
            code_ld["license"] = f"https://spdx.org/licenses/{m['license']}"
        if m.get("pushed_at"):
            code_ld["dateModified"] = m["pushed_at"]
        if agents:
            code_ld["runtimePlatform"] = agents
        self.page(lang, repo_path(s), title=title, description=meta_desc, body=body,
                  crumbs=[(tr(group, "label", lang), f"/type/{s['group']}/"), (name, repo_path(s))],
                  jsonld=[code_ld], lastmod=max(d.updated, str(s.get("checked") or "")))

    def tested_round(self, d: Data, s: dict, run: str, lang: str) -> str:
        """项目页「实测」一节里，这个项目参加过的一轮实测的成绩。"""
        zh_n, en_n, anchor = ROUNDS[run]
        slug = s["repo"].replace("/", "__")
        out = f"{REPO_URL}/tree/main/evals/runs/{run}/{slug}"
        links = (f'<a href="{url(lang, "/evals/")}#{anchor}">{L(lang, "看点评", "Read the results")}</a> · '
                 + f'<a href="/evals/{anchor}/">{L(lang, "看每次运行的完整过程", "See every step of each run")}</a> · '
                 + f'<a href="{out}">{L(lang, "看它的原始产出", "See its raw output")}</a></p>')
        if build_evals.judge.spec(run).pairing == "all":
            st, score = d.standings.get((run, slug), {}), ""
            if "opus" in st:
                place, n, _, _ = st["opus"]
                w, ti, lo = st["vs_base"]
                score = L(lang, f"和另外 {n - 1} 个参赛者（含不装 skill 的对照组）两两盲比，积分第 {place} 名（共 {n} 名）；"
                                f"对对照组三次 {w} 赢 {ti} 平 {lo} 输。",
                          f"Compared blind with the other {n - 1} entrants, including a no-skill control, it placed "
                          f"{ordinal(place)} of {n} on points; against the control over three runs it won {w}, tied {ti}, lost {lo}. ")
            if "gpt" in st:
                score += L(lang, f"换 GPT 复核：积分第 {st['gpt'][0]} 名。", f"Re-judged by GPT: placed {ordinal(st['gpt'][0])}. ")
            kind = (("骨架", "on 60-episode series outlines") if getattr(build_evals.judge.spec(run), "bare", False)
                    else ("选题", "on story premises"))
            return "<p>" + L(lang, f"参加了{zh_n}{kind[0]}实测。", f"Took part in {en_n} of our tests, {kind[1]}. ") + score + links
        rec = d.duels.get((run, slug), {})
        score = ""
        if rec:
            sc, ol = rec.get("script", [0, 0, 0]), rec.get("outline", [0, 0, 0])
            score = L(lang, f"和不装 skill 的对照组盲比三次：剧本 {sc[0]} 赢 {sc[1]} 平 {sc[2]} 输，人物大纲 {ol[0]} 赢 {ol[1]} 平 {ol[2]} 输。",
                      f"Blind comparisons with a no-skill control over three runs: scripts {sc[0]} won, {sc[1]} tied, "
                      f"{sc[2]} lost; characters and outline {ol[0]} won, {ol[1]} tied, {ol[2]} lost. ")
        gpt = d.duels_gpt.get((run, slug), {})
        if gpt:
            gs, go = gpt.get("script", [0, 0, 0]), gpt.get("outline", [0, 0, 0])
            score += L(lang, f"换 GPT 复核：剧本 {gs[0]} 赢 {gs[1]} 平 {gs[2]} 输，人物大纲 {go[0]} 赢 {go[1]} 平 {go[2]} 输。",
                       f"Re-judged by GPT: scripts {gs[0]} won, {gs[1]} tied, {gs[2]} lost; characters and outline "
                       f"{go[0]} won, {go[1]} tied, {go[2]} lost. ")
        return "<p>" + L(lang, f"参加了{zh_n}剧本实测。", f"Took part in {en_n} of our script tests. ") + score + links

    def content(self, lang: str, slug: str, crumbs: list[tuple[str, str]]) -> None:
        raw = (WEB / "content" / lang / f"{slug.replace('/', '__')}.html").read_text(encoding="utf-8")
        m = re.match(r"<!--\s*\n(.*?)\n-->\s*\n", raw, re.S)
        fields = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
        fields = {k.strip(): v.strip() for k, v in fields.items()}
        body = self.fill(raw[m.end():], lang)
        if slug == "evals":
            body = self.evals_entry(body, lang)
        updated = fields.get("updated", self.d.updated)
        path = f"/{slug}/"
        jsonld = [{"@context": "https://schema.org", "@type": "Article", "headline": fields["title"],
                   "description": fields["description"], "inLanguage": LANGS[lang]["hreflang"],
                   "dateModified": updated, "author": publisher(), "publisher": publisher(),
                   "mainEntityOfPage": abs_url(lang, path)}]
        if slug == "glossary":
            terms = re.findall(r'<dt id="([^"]+)">(.*?)</dt>\s*<dd>(.*?)</dd>', body, re.S)
            jsonld.append({"@context": "https://schema.org", "@type": "DefinedTermSet",
                           "name": fields["title"], "url": abs_url(lang, path),
                           "hasDefinedTerm": [{"@type": "DefinedTerm", "name": re.sub("<[^>]+>", "", t),
                                               "description": re.sub(r"\s+", " ", re.sub("<[^>]+>", "", dd)).strip(),
                                               "url": abs_url(lang, path) + "#" + i} for i, t, dd in terms]})
        page = (f'<article class="prose">{self.h1(lang, fields["title"])}{body}'
                f'<p class="updated">{L(lang, "更新于", "Updated")} {updated}</p></article>')
        guide = slug.startswith("guides/")
        if guide:
            library = learning.contents()
            refs = library[0][slug.rsplit("/", 1)[-1]]["references"]
            jsonld[0]["citation"] = [ref["source"] for ref in refs]
            page = learning.lesson(self, lang, slug, fields, body, library)
            still = re.search(r'<img [^>]*src="(/static/[-a-z0-9]+\.(?:png|webp|jpg))"', page)
            if still:
                jsonld[0]["image"] = BASE + still[1]
        self.page(lang, path, title=fields.get("seo_title", fields["title"]), description=fields["description"],
                  body=page, crumbs=crumbs + [(fields.get("crumb", fields["title"]), path)], jsonld=jsonld,
                  lastmod=updated, og_type="article", wide=guide)

    def evals_entry(self, body: str, lang: str) -> str:
        """实测页：第一屏开头那段话下面一扇门（T196）；第一轮剧本实测的「主要发现」下面再放深色框。
        写剧站用的三个 skill 就是这一轮两位评审都判三次全赢对照组的其中三个。"""
        lead_end = body.find("</p>")
        if lead_end >= 0:
            lead_end += len("</p>")
            more = learning.related_reading(("does-a-skill-help", "ai-script-cost-and-wait"))
            body = body[:lead_end] + self.evals_door(lang) + more + body[lead_end:]
        start = body.find('<h2 id="round-1">')
        end = body.find("</ol>", start) if start >= 0 else -1
        if end < 0:
            print("提示：实测页没找到第一轮的「主要发现」，这次没放去写剧本的入口。")
            return body
        end += len("</ol>")
        box = self.write_box(
            lang, "sds-evals-r1",
            L(lang, "这一轮胜出的写法，现在能直接替你写", "This round's winning approach can now write for you"),
            L(lang, "上面剧本三次全赢对照组的 drama-skills、山音编剧大师、screenwriting-skills，现在能在线跑。写一句话，写长剧时从中抽两个，加官方写法，各写一份方案，你盲着挑。",
              "Three of the skills above that beat the control on scripts in all three runs, drama-skills, Shanyin and screenwriting-skills, now run online. Write one sentence; for a long drama two of them and the official way each write a pitch, and you pick blind."))
        return body[:end] + box + body[end:]

    def fill(self, text: str, lang: str) -> str:
        d = self.d
        wx = SITE["wechat"]["name"]
        langs = [s["lang"] for s in d.skills]
        repl = {
            "agent": AGENT[lang], "count": str(len(d.indexed)), "platforms": str(len(d.skills) - len(d.indexed)),
            "ignored": str(len(d.ignored)), "updated": d.updated, "repo_url": REPO_URL,
            "skill_files": str(sum(len(v.get("skills", [])) for v in d.index.values())),
            "lang_zh": str(langs.count("zh")), "lang_en": str(langs.count("en")), "lang_multi": str(langs.count("multi")),
            "no_license": str(sum(1 for s in d.skills if not d.m(s).get("license"))),
            "maintainer_line": (L(lang, f"由公众号「{wx}」维护。", f"Maintained by the WeChat account 「{wx}」.") if wx else
                                L(lang, "由 GitHub 用户 UnderleveledBuilder 维护。", "Maintained by UnderleveledBuilder on GitHub.")),
        }
        return re.sub(r"\{\{(\w+)\}\}", lambda m: repl[m.group(1)], text)

    def not_found(self):
        for lang in LANGS:
            tr = functools.partial(self.catalog.translate, lang=lang, path="/404.html")
            title = e(tr("页面不存在"))
            copy = e(tr("这个地址没有内容，可能项目改名或被移除了。"))
            go = e(tr("返回首页"))
            doc = f"""<!doctype html><html lang="{LANGS[lang]["hreflang"]}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Awesome Short Drama Skills</title><meta name="robots" content="noindex">
<link rel="icon" href="/static/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="{self.css}"></head>
<body><div class="wrap"><main><h1 class="display">{title}</h1><p>{copy}</p>
<a href="{url(lang, "/")}" class="btn primary">{go}</a></main></div></body></html>"""
            if not self.extract:
                self.write(lang, "/404.html", doc)

    # ───────────────────────── 机器可读文件 ─────────────────────────

    def data_json(self) -> None:
        d = self.d
        def labels(zh, en=None):
            return {lang: self.catalog.translate(en if lang == "en" and en else zh, lang, "/data.json")
                    for lang in LANGS}

        items = []
        for s in d.skills:
            m = d.m(s)
            idx = d.index.get(s["repo"], {})
            items.append({
                "repo": s["repo"], "name": display_name(s), "github": f"https://github.com/{s['repo']}",
                "page": {lang: abs_url(lang, repo_path(s)) for lang in LANGS},
                "desc": labels(s["desc"], s.get("desc_en")),
                "note": labels(s["note"], s.get("note_en")) if s.get("note") else None,
                "overview": labels(**d.overviews[s["repo"]]) if s["repo"] in d.overviews else None,
                "type": s["group"], "stages": s["stages"], "models": s.get("models", []), "agents": s.get("agents", []),
                "format": s["format"], "language": s["lang"], "featured": s.get("tier") == "featured",
                "install": install_cmd(s), "checked": str(s["checked"]) if s.get("checked") else None,
                "stars": m.get("stars"), "pushed_at": m.get("pushed_at"), "license": m.get("license"),
                "archived": m.get("archived", False), "skill_count": m.get("skill_count"),
                "skills": [k["name"] for k in idx.get("skills", [])],
            })
        t = d.taxonomy
        out = {
            "name": "Awesome Short Drama Skills", "url": BASE + "/", "source": REPO_URL, "license": "CC0-1.0",
            "license_note": "CC0 covers our summaries, notes and categories. Linked repos keep their own licenses.",
            "updated": d.updated, "count": len(items),
            "taxonomy": {
                "types": {k: labels(g["label"], g.get("label_en")) for k, g in t["groups"].items()},
                "stages": {k: labels(st["label"], st.get("label_en")) for k, st in t["stages"].items()},
                "models": {k: labels(v, t["models_en"].get(k, v)) for k, v in t["models"].items()},
            },
            "items": items,
            "languages": {k: abs_url(k, "/llms.txt") for k in LANGS},
            "guides": [{"title": titles, "page": {k: abs_url(k, path) for k in LANGS}}
                       for path, titles in self.titles.items() if path.startswith("/guides/") and path != "/guides/"],
        }
        if self.extract:
            return
        (self.dist / "data.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def llms(self) -> None:
        _, routes = learning.contents()
        languages = " · ".join(f'[{item["name"]}]({abs_url(k, "/llms.txt")})' for k, item in LANGS.items())
        for lang in LANGS:
            tr = functools.partial(self.catalog.translate, lang=lang, path="/llms.txt")
            def entry(path):
                return f"- [{self.titles[path][lang]}]({abs_url(lang, path)})"
            lines = ["# Awesome Short Drama Skills", "", languages, "",
                     "> " + tr("学习中心提供操作步骤、提示词和示例。清单按阶段、模型和类型整理开源工具。人工核对过仓库说明和分类，不等于实测过效果。"),
                     "", tr("我们撰写的简介、点评和分类按 CC0 发布。仓库自述和 SKILL.md 说明归原作者所有。安装前请读项目说明和许可证。"),
                     "", entry("/"), entry("/guides/"), entry("/glossary/"), entry("/about/"),
                     f"- [GitHub]({REPO_URL})", f"- [data.json]({BASE}/data.json)",
                     f"- [sitemap.xml]({BASE}/sitemap.xml)"]
            lines.extend(["", "## " + tr("模板和免费工具"), "", entry(creator_library.TEMPLATE),
                          entry(creator_library.WATCH), entry(creator_library.HUB)])
            lines.extend(entry(p) for p in self.titles if p.startswith("/tools/") and p != creator_library.HUB)
            lines.append(f'- [{tr("下载 11 个切点的实测表")} CSV]({abs_url(lang, creator_cutlist.PATH)}cut-times.csv)')
            for key, slugs in routes.items():
                goal = self.catalog.translate(learning.ROUTES[key][1], lang, "/guides/")
                lines.extend(["", f"## [{goal}]({abs_url(lang, '/guides/')}#{key})", ""])
                lines.extend(entry(learning.guide_url(slug)) for slug in slugs)
            lines.extend(["", "## " + tr("实测"), "", tr("原始需求、输入、运行日志、匿名稿和评审原话按原语言保留。结果只适用于记录中的模型、任务和运行条件。"),
                          entry("/evals/"), f"- [GitHub]({REPO_URL}/tree/main/evals/runs)"])
            lines.extend(entry(p) for p in self.titles if p.startswith("/evals/round-") and p.count("/") == 3)
            lines.extend(["", "## " + tr("选工具"), ""])
            lines.extend(entry(p) for p in self.titles if p.startswith(("/stage/", "/model/", "/type/", "/packs/")))
            lines.extend(entry(repo_path(s)) for s in self.d.skills)
            lines.extend(["", "## " + tr("英文样稿原文"), ""])
            lines.extend(entry(p) for p in self.titles if p.startswith("/samples/"))
            extra = [entry(p) for p in self.titles if p != "/" and not p.startswith(
                ("/stage/", "/model/", "/type/", "/packs/", "/guides/", "/skills/", "/samples/", "/evals/", "/about/", "/glossary/",
                 "/templates/", "/watch/", "/tools/"))]
            if extra:
                lines.extend(["", "## " + tr("查资料"), "", *extra])
            if lang == "en":
                lines.extend(self.test_notes())
            if not self.extract:
                self.write(lang, "/llms.txt", "\n".join(lines) + "\n")

    def test_notes(self):
        lines = []
        lines += ["", "## Tests",
                  f"- [Round three: whole-series outlines for one shared premise]({abs_url('en', '/evals/')}#round-3): all 20 "
                  "skills from rounds one and two and a no-skill control each wrote the whole-series outline (how all 60 "
                  "episodes unfold, no episode outlines or script) for the same premise card, a vertical short drama made "
                  "entirely by AI, within 3,000 characters; three runs each with the same model (Claude Code, claude-opus-5-5). "
                  "Every entry was compared blind with every other; the reviewer prompt only states the goal, picking the "
                  "outline viewers are more likely to watch to the end. Both reviewers (Opus and GPT) ranked four skills in "
                  "their top five and above the control: zhu5859243-free/hongguo-shortdrama-screenwriting, "
                  "adoria111/emma-screenwriting-skills, Tomsawyerhu/Chinese-WebNovel-Skill and "
                  "lixiaoxiao9888-create/short-drama-factory. The two reviewers agreed less than in round two.",
                  f"- [Round three full record]({abs_url('zh', '/evals/round-3/')}) (Chinese): every run, every outline, "
                  "the prompt and verdict of every blind comparison (judged by Opus, re-judged by GPT), reviewer health checks "
                  "and the process log.",
                  f"- [Round two: premise skills for web novels and short dramas]({abs_url('en', '/evals/')}#round-2): 11 web "
                  "novel and short drama premise skills and a no-skill control each chose a premise for a new revenge-fantasy "
                  "story that could become a web novel or a vertical short drama (no genre, length or platform given), three "
                  "runs each with the same model (Claude Code, claude-opus-5-5). Every entry was compared blind with every "
                  "other; reviewers judge as if AI will make the whole drama, so effects and big casts cost no points. Both "
                  "reviewers (Opus and GPT) put the same three skills on top: Tomsawyerhu/Chinese-WebNovel-Skill, "
                  "lingfengQAQ/webnovel-writer and Hao0321/ai-short-drama; the no-skill control placed 9th of 12 with both.",
                  f"- [Round two full record]({abs_url('zh', '/evals/round-2/')}) (Chinese): every run, the anonymous premises, "
                  "the prompt and verdict of every blind comparison (judged by Opus, re-judged by GPT), reviewer health checks "
                  "and the process log.",
                  f"- [Round one: script-writing skills on an open brief]({abs_url('en', '/evals/')}#round-1): a one-line brief "
                  "(a vertical short drama, 60 episodes of 1-2 minutes, no genre or plot) given to 10 script-writing skills and a "
                  "no-skill control, three runs each with the same model (Claude Code, claude-opus-5-5), compared blind with the "
                  "control, judged as if AI will make the whole drama. Both reviewers found four skills beating the control in all "
                  "three runs on both scripts and outlines: zenstory-ai/drama-skills, Shanyin-ai/shanyin-screenwriting-master, "
                  "jtydhr88/screenwriting-skills and adoria111/emma-screenwriting-skills. Skills changed which kind of story got "
                  "written, but the model's default names "
                  "(a character called Xiaoman in 15 of 33 drafts) appeared regardless of skill.",
                  f"- [Round one full record]({abs_url('zh', '/evals/round-1/')}) (Chinese): every input, every step of every run, "
                  "the anonymous drafts, the prompt and verdict of every blind comparison (judged by Opus, re-judged by GPT), "
                  "reviewer health checks and the process log; numbers are recomputed from the raw data at build time.",
                  f"- Raw outputs, logs, story cards and every blind comparison: {REPO_URL}/tree/main/evals/runs"]
        lines += ["", "## Optional", f"- [Full data as JSON]({BASE}/data.json)", f"- [GitHub source]({REPO_URL})", ""]
        return lines

    def sitemap(self) -> None:
        # sitemap.xml 是索引，按语言分文件：GSC 能分开看各语种收录；
        # 头条站长平台写着"不超过 300 条"（说的是条数还是文件数没写清），所以每个文件再按 300 条切
        rows: dict = {lang: [] for lang in LANGS}
        for path, lastmod in self.pages:
            alts = "".join(f'<xhtml:link rel="alternate" hreflang="{LANGS[x]["hreflang"]}" href="{abs_url(x, path)}"/>'
                           for x in LANGS)
            alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{abs_url("zh", path)}"/>'
            for lang in LANGS:
                rows[lang].append((lastmod, f"<url><loc>{abs_url(lang, path)}</loc><lastmod>{lastmod}</lastmod>{alts}</url>"))
        index = []
        for lang, items in rows.items():
            for i in range(0, len(items), SITEMAP_MAX):
                chunk = items[i:i + SITEMAP_MAX]
                name = f"sitemap-{lang.lower()}-{i // SITEMAP_MAX + 1}.xml"
                (self.dist / name).write_text(
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
                    + "\n".join(r for _, r in chunk) + "\n</urlset>\n", encoding="utf-8")
                index.append(f"<sitemap><loc>{BASE}/{name}</loc><lastmod>{max(m for m, _ in chunk)}</lastmod></sitemap>")
        (self.dist / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(index) + "\n</sitemapindex>\n", encoding="utf-8")
        if SITE.get("indexnow_key"):
            (self.dist / f"{SITE['indexnow_key']}.txt").write_text(SITE["indexnow_key"], encoding="utf-8")
        (self.dist / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")

    def build(self, extract: Path | None = None):
        self.extract = extract
        if extract and extract.resolve() == (WEB / "i18n").resolve():
            raise SystemExit("提取目录不能指向译文目录 web/i18n")
        with tempfile.TemporaryDirectory(dir=WEB) as scratch:
            self.dist = Path(scratch) / "dist"
            if not extract:
                # Keep the retired in-house stills, cuts, captions and scripts out of the public build.
                shutil.copytree(WEB / "static", self.dist / "static", ignore=shutil.ignore_patterns(
                    "drummer-*", "rehearsal*", "rain-*.png", "learning*.svg", "blocking.svg", "workshops.js"))
                for name in ("_headers", "_routes.json"):
                    shutil.copy(WEB / name, self.dist / name)
            self.footers = {
                lang: Body(self.footer("en" if lang == "en" else "zh"), "/").render(
                    functools.partial(self.catalog.translate, lang=lang, path="/"), lang, BASE, WRITE_URL)
                for lang in LANGS
            }
            self.pages_build()
            self.render_pages()
            creator_templates.files(self)
            creator_cutlist.files(self)
            case_hub.files(self)
            self.not_found()
            self.data_json()
            self.llms()
            if extract:
                self.catalog.save_missing(extract)
                return
            self.catalog.check()
            guide_search.check_titles(self.titles)
            check_referrers(self.dist)
            check_guides(self.dist)
            self.sitemap()
            previous = Path(scratch) / "previous"
            if DIST.exists():
                DIST.rename(previous)
            try:
                self.dist.rename(DIST)
            except OSError:
                if previous.exists():
                    previous.rename(DIST)
                raise

    def pages_build(self):
        d = self.d
        for lang in ("zh", "en"):
            self.home(lang)
            self.stage_index(lang)
            for k, st in d.taxonomy["stages"].items():
                self.stage(lang, k, st)
            self.model_index(lang)
            for k, label in tr(d.taxonomy, "models", lang).items():
                self.model(lang, k, label)
            self.type_index(lang)
            for k, g in d.groups.items():
                self.type_page(lang, k, g)
            self.packs(lang)
            for s in d.skills:
                self.repo(lang, s)
            if lang == "zh":
                learning.guides_index(self, lang)
                creator_library.page(self)
                creator_tools.pages(self)
                creator_templates.pages(self)
                creator_watch.pages(self)
            self.content_pages(lang)
        for s in d.samples:
            self.sample(s)
        build_evals.build(self, ROUNDS, REPO_URL, repo_path, display_name)

    def content_pages(self, lang):
        for item in sorted((WEB / "content" / lang).glob("*.html")):
            slug = item.stem.replace("__", "/")
            if (not re.fullmatch(r"[\w.-]+(?:/[\w.-]+)*", slug) or {"..", "."}.intersection(slug.split("/"))
                    or "/" + slug.split("/")[0] in {item["prefix"] for item in LANGS.values()}):
                raise ValueError(f"非法或与语言路径冲突的网页名 {item.name}")
            crumbs = [(L(lang, "学习中心", "Learning center"), "/guides/")] if slug.startswith("guides/") else []
            self.content(lang, slug, crumbs)


def cut_fonts(chars: set[str]) -> None:
    """把抖音美好体 Bold 切成只含中文大标题用字的 woff2，改名 sds-zh-display。源文件从固定的提交下载，核对 SHA-256。
    zh-display.txt 第一行是切进去的字，第二行是这款字体本来就没有的字（用系统字体，不再提示）。"""
    import urllib.request
    from pathlib import Path
    from fontTools import subset  # pip install 'fonttools<4.60' brotli
    from fontTools.ttLib import TTFont
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "DouyinSansBold.ttf"
        with urllib.request.urlopen(DOUYIN["url"], timeout=60) as r:
            src.write_bytes(r.read())
        if hashlib.sha256(src.read_bytes()).hexdigest() != DOUYIN["sha256"]:
            raise SystemExit(f"{DOUYIN['url']}：SHA-256 对不上")
        font = TTFont(src)
        cmap = font.getBestCmap()
        have = "".join(sorted(c for c in chars if ord(c) in cmap))
        absent = "".join(sorted(c for c in chars if ord(c) not in cmap))
        o = subset.Options()
        o.flavor = "woff2"
        o.layout_features = ["*"]
        o.name_IDs = ["*"]
        o.recalc_timestamp = False
        o.drop_tables = subset.Options().drop_tables + ["GSUB"]  # 源文件的 GSUB 有一段 fontTools 读不了；标题用不到替换
        sub = subset.Subsetter(o)
        sub.populate(text=have)
        sub.subset(font)
        for rec in font["name"].names:  # OFL 保留了原名：改过的版本要换名字
            if rec.nameID in (1, 3, 4, 6, 16, 17, 18, 21, 22):
                rec.string = ("sds-zh-display" if rec.nameID in (1, 4, 6, 16, 18, 21)
                              else "Bold" if rec.nameID in (17, 22) else "sds-zh-display-subset")
        font.flavor = "woff2"
        font.save(FONTS / "zh-display.woff2")
    ZH_DISPLAY_CHARS.write_text(f"{have}\n{absent}\n", encoding="utf-8")
    print(f"已切 web/static/fonts/zh-display.woff2：{len(have)} 个字，{(FONTS / 'zh-display.woff2').stat().st_size // 1024} KB"
          + (f"；字体里没有：{absent}" if absent else "") + "。")


def check_referrers(directory: Path) -> None:
    # 去写剧站的 from=（T196）：dist 里所有链接和表单里的都要合 FROM_OK，不合的写剧站整条丢掉，所以报错退出
    bad = sorted({f"{p.relative_to(directory)}: {v}" for p in directory.rglob("*.html")
                  for v in re.findall(r'write\.shortdramaskills\.com/[^"\'\s]*?[?&](?:amp;)?from=([^&"#\'\s]*)'
                                      r'|name="from" value="([^"]*)"', p.read_text(encoding="utf-8"))
                  for v in v if v and not FROM_OK.fullmatch(v)} |
                 {f"{p.relative_to(directory)}: (空)" for p in directory.rglob("*.html")
                  if re.search(r'[?&](?:amp;)?from=(?:&|"|#)', p.read_text(encoding="utf-8"))})
    if bad:
        raise SystemExit(f"{len(bad)} 处 from= 不合写剧站的规矩 {FROM_OK.pattern}：{'；'.join(bad[:8])}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--serve", action="store_true", help="生成后启动本地预览 http://localhost:8000")
    ap.add_argument("--fonts", action="store_true", help="按这次生成的中文大标题重切标题字体，再生成一遍")
    ap.add_argument("--extract", type=Path, help="仅导出缺失或无效的译文，不修改 web/dist")
    args = ap.parse_args()
    site = Site(Data())
    if args.extract:
        site.build(args.extract)
        return
    site.build()
    if args.fonts:
        cut_fonts(site.display_chars)
        site = Site(Data())
        site.build()
    have = set(ZH_DISPLAY_CHARS.read_text(encoding="utf-8").replace("\n", "")) if ZH_DISPLAY_CHARS.exists() else set()
    if missing := site.display_chars - have:
        print(f"提示：中文大标题里有 {len(missing)} 个字不在标题字体里（{''.join(sorted(missing))}），这些字会用系统字体显示；"
              "运行 python3 scripts/build_site.py --fonts 重切。")
    n = sum(1 for _ in DIST.rglob("index.html"))
    print(f"已生成 {DIST.relative_to(ROOT)}：{n} 个页面（{len(LANGS)} 种语言，每种 {len(site.pages)} 页）。")
    # 把 skill 叫成编剧的说法（T196）：只扫本站自己写的页，实测记录页里是原稿和评审原文，不扫
    named = sorted({str(p.relative_to(DIST)) for p in DIST.rglob("*.html") if "/evals/round-" not in str(p)
                    and WRITER_WORDS.search(re.sub(r"<[^>]+>", " ", p.read_text(encoding="utf-8")))})
    if named:
        print(f"提示：{len(named)} 页把 skill 叫成了「编剧」或 writer（{'、'.join(named[:5])}{' 等' if len(named) > 5 else ''}），"
              "改成「两个 skill 加官方写法各写一份方案」这类说法。")
    clash = {k: sorted(v) for k, v in FROM_SEEN.items() if len({x.lower() for x in v} - {k}) > 1}  # 原名不同、截完一样
    if clash:
        print(f"提示：这些 from= 截短后撞名，分不出是哪一处：{clash}")
    # 写剧站的名字只放在 AGENT 一处（T196）：别处写死了，改名时会漏
    stuck = [f"{p.relative_to(ROOT)}:{i}" for p in [ROOT / "scripts" / "build_site.py", *sorted((WEB / "content").rglob("*.html"))]
             for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
             if any(v in line for v in AGENT.values()) and not line.startswith("AGENT = ")]
    if stuck:
        print(f"提示：写剧站的名字写死在 {'、'.join(stuck[:5])}；改成从 AGENT 取（content 里写 {{{{agent}}}}）。")
    if args.serve:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=DIST)
        print("预览：http://localhost:8000")
        http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler).serve_forever()


if __name__ == "__main__":
    main()
