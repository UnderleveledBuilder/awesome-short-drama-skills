"""Stable links between the lessons, downloads, tools and creator videos."""
from html import escape

import creator_tools

WATCH = "/watch/foyege/"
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
    TEMPLATE: "下载空白剧本和分镜表",
    WATCH: "弗曳哥的写实人像与镜头设计",
    WATCH + "#compare": "对照第三集的两次转焦",
    WATCH + "#skin": "写实皮肤的六个要点",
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
      <section><h2>制作方法与模板</h2>
        <a class="creator-demo" href="{WATCH}">
          <span class="creator-paper" aria-hidden="true">2K<br>5 s</span>
          <div><strong>弗曳哥的写实人像与镜头设计</strong><p>从生图参数到五秒动作提示词，再用两次转焦安排视线</p></div>
        </a>
        <a class="creator-demo" href="{TEMPLATE}">
          <span class="creator-paper" aria-hidden="true">1–1<br>△<br>1–2<br>△</span>
          <div><strong>下载空白剧本和分镜表</strong><p>对照弗曳哥第三集的两次转焦，下载剧本 TXT 和分镜 CSV</p></div>
        </a>
      </section>
      <a href="/guides/#process-tree">按制作步骤查教程 →</a>
    </div>"""
    site.page("zh", HUB, title="免费短剧制作工具：成本、分镜时长、选模型和角色接戏",
              description="估算 AI 短剧制作成本，编排镜头秒数，比较七种视频模型，核对前后镜头中的服装与道具。附镜头拆解和可下载的空白表格。",
              body=body, crumbs=[("学习中心", "/guides/"), (title, HUB)], lastmod="2026-12-21",
              jsonld=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": title,
                       "url": site_url(), "inLanguage": "zh-CN"}], wide=True)


def site_url():
    from build_site import BASE
    return BASE + HUB
