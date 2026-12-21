"""Shared, script-free paths into a case, individual shots and production guides."""
from process_tree import FILM

CASE = f"/guides/{FILM}/"
SHOTS = (
    ("舞会邀约", "ball"),
    ("马尔芙选角", "casting"),
    ("雪地转焦", "snow"),
    ("车窗转脸", "turn"),
)


FEATURED = {
    "ancestra-ai-film": "《ANCESTRA》实拍与 AI 镜头如何衔接",
    "air-head-ai-film": "《Air Head》怎样保持气球角色一致",
}


def _examples():
    # Keep the excerpts beside the case on the index and at the end of the case.
    # Each destination explains the shot and cites the model maker's guide.
    films = "".join(f'<a href="/guides/{slug}/">{title}</a>' for slug, title in FEATURED.items())
    return f"""<section class="ld-examples">
      <h2>更多影片与制作实例</h2>{films}
      <a href="/guides/seedance-multi-shot-tested/#part-1">售票处 · 换镜头，让台词转为画外音</a>
      <a href="/guides/kling-image-to-video/#shoot">办公室 · 跟拍时的两次停步</a>
      <a href="/templates/vertical-drama-script/#episode">《心灵捕手》剧本读法</a>
    </section>"""


def render():
    shots = "".join(f'<a href="{CASE}#scene-{key}">{label}</a>' for label, key in SHOTS)
    return f"""<nav class="ld-menu" aria-label="浏览学习中心">
      <a href="#cases">影片案例</a>
      <a href="#process-tree">制作全流程</a>
      <a href="/watch/foyege/#methods">查画面问题</a>
      <a href="/tools/video-models/">选视频模型</a>
    </nav>
    <div id="cases" class="ld-cases">
      <section class="ld-feature">
        <h2><a href="{CASE}"><span>《哈利·波特》女版马尔福 · 弗曳哥</span><small>完整拆解 →</small></a></h2>
        <nav aria-label="弗曳哥镜头精选">{shots}</nav>
      </section>
      {_examples()}
    </div>"""


def further():
    return f"""<div id="more-cases" class="ld-further">
      {_examples()}
      <nav aria-label="继续了解制作工艺">
        <a href="/guides/#process-tree">从选题到交片</a>
        <a href="/guides/image-to-video/#choose">按型号查提示词和参数</a>
      </nav>
    </div>"""
