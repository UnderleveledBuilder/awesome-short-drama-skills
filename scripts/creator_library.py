"""Stable links between the lessons, downloads, tools and original film."""
from html import escape
import re

import creator_tools

WATCH = "/watch/rehearsal/"
TEMPLATE = "/templates/vertical-drama-script/"
HUB = "/tools/"
COST = HUB + "production-cost/"
TIME = HUB + "shot-duration/"
MODELS = HUB + "video-models/"
CAST = HUB + "character-continuity/"

LABELS = {
    COST: "计算制作成本",
    TIME: "计算每镜时长",
    MODELS: "筛选视频模型",
    CAST: "检查角色接戏",
    TEMPLATE: "下载一集剧本和分镜模板",
    WATCH: "看成片和五镜原片",
    WATCH + "#compare": "对比首帧和首尾帧试片",
    WATCH + "#skin": "对照窗光与磨皮",
}
LESSONS = {
    "write-script-with-ai": (TEMPLATE, TIME),
    "vertical-drama-script-format": (TEMPLATE, TIME),
    "short-drama-hooks": (TEMPLATE,),
    "common-ai-script-problems": (CAST, TEMPLATE),
    "ai-script-cost-and-wait": (COST,),
    "can-ai-short-drama-make-money": (COST,),
    "what-is-ai-short-drama": (TEMPLATE, WATCH, COST),
    "character-design": (CAST, WATCH + "#skin"),
    "seedance-prompt-guide": (TIME, WATCH),
    "seedance-multi-shot-tested": (CAST, TIME),
    "what-is-seedance": (MODELS,),
    "foyege-ai-film": (WATCH, TIME, CAST),
    "image-to-video": (MODELS, WATCH + "#compare"),
}


def links(slug):
    targets = LESSONS.get(slug, (MODELS, WATCH + "#compare") if slug.endswith("-image-to-video") else ())
    if not targets:
        return ""
    return '<nav class="creator-next">' + ''.join(
        f'<a href="{t}">{escape(LABELS[t])} →</a>' for t in targets) + '</nav>'


def page(site):
    rows = ''.join(
        f'<li><a href="/tools/{slug}/"><span aria-hidden="true">0{i}</span>'
        f'<div><strong>{escape(heading)}</strong><p>{escape(promise)}</p></div>'
        '<b aria-hidden="true">↗</b></a></li>'
        for i, (slug, heading, promise, _, _) in enumerate(creator_tools.TOOLS, 1))
    title = "免费 AI 短剧制作工具"
    body = f"""<div class="creator-shelf">
      {site.h1("zh", title)}
      <p class="lead">直接在浏览器里操作。无需注册，输入的内容留在本页。</p>
      <ol>{rows}</ol>
      <section><h2>从现成素材开始</h2>
        <a class="creator-demo" href="{WATCH}">
          <img src="/static/rehearsal-1.png" alt="雨夜排练厅的第一镜" width="1672" height="941">
          <div><strong>看 15 秒成片，拆出五个镜头</strong><p>原片、首帧、生成指令和剪辑时间表</p></div>
        </a>
        <a class="creator-demo" href="{TEMPLATE}">
          <span class="creator-paper" aria-hidden="true">1–1<br>△<br>1–2<br>△</span>
          <div><strong>下载一集 60 秒竖屏剧本</strong><p>一集完整范例、12 镜分镜表和两份空白模板</p></div>
        </a>
      </section>
      <a href="/guides/#process-tree">按制作步骤查教程 →</a>
    </div>"""
    site.page("zh", HUB, title="免费短剧制作工具：成本、分镜时长、选模型和角色接戏",
              description="估算 AI 短剧制作成本，编排镜头秒数，比较七种视频模型，核对前后镜头中的服装与道具。附完整剧本和可下载表格。",
              body=body, crumbs=[("学习中心", "/guides/"), (title, HUB)], lastmod="2026-12-21",
              jsonld=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": title,
                       "url": site_url(), "inLanguage": "zh-CN"}], wide=True)


def site_url():
    from build_site import BASE
    return BASE + HUB


# Keep PNG originals as the download, structured image and old-browser fallback.
# img srcset also works inside the comparison control without changing its DOM.
STILL = re.compile(r'(<img\b[^>]*?\bsrc="/static/)((?:drummer-(?:night|up|cast|portrait|flat)|rehearsal-[1-5]))(\.png")')
POSTER = re.compile(r'poster="/static/(drummer-(?:night|up)|rehearsal-[1-5])\.png"')


def previews(markup):
    def preview(match):
        choices = ", ".join(f"/static/previews/{match[2]}-{size}.webp {size}w" for size in (480, 960, 1600))
        return f'{match[0]} srcset="{choices}" sizes="(max-width: 768px) 92vw, 800px"'
    return POSTER.sub(r'poster="/static/previews/\1-960.webp"', STILL.sub(preview, markup))
