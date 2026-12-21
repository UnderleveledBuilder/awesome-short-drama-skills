"""Reusable direct links, local media and practice material for the video lessons."""

# key, version, outcome, catalog model key (when a matching page exists)
MODELS = (
    ("seedance", "即梦 Seedance 2.5", "首尾帧和全能参考怎么选", "seedance"),
    ("kling", "可灵 3.0 / Omni", "关掉多镜头，再决定是否绑定角色", "kling"),
    ("wan", "万相 2.7", "保留前两秒，用尾帧续写", "wan"),
    ("hailuo", "海螺 2.3 / MiniMax H3", "单图拍 6 秒，或双帧拍 5 秒", "minimax"),
    ("veo", "Flow · Veo 3.1 Lite", "6 秒剪到 5 秒，提前安排停顿", "veo"),
    ("runway", "Runway Gen-4.5", "图片定开场，动作稿固定机位", None),
    ("grok", "Grok Imagine", "看两次真实生成，比较首帧和双帧", None),
)
HUB = "image-to-video"
CAST = "character-design"
LESSONS = (HUB, *(f"{key}-image-to-video" for key, *_ in MODELS))
CATALOG = {catalog: f"{key}-image-to-video" for key, _, _, catalog in MODELS if catalog}


def menu():
    cards = "".join(f'<a href="/guides/{key}-image-to-video/"><b>{name}</b><span>{goal}</span></a>'
                    for key, name, goal, _ in MODELS)
    return f'<nav class="workshop-models" aria-label="按视频模型找教程">{cards}</nav>'


def kit():
    return """<div class="frame-kit">
      <a href="/static/drummer-night.png" download><img src="/static/drummer-night.png" width="1672" height="941"
        alt="低头读手机"><span>下载首帧 · 低头</span></a>
      <a href="/static/drummer-up.png" download><img src="/static/drummer-up.png" width="1672" height="941"
        alt="抬眼看左窗"><span>下载尾帧 · 抬眼</span></a>
    </div>"""


def takes():
    return """<section class="take-lab">
      <div class="take-pair">
        <figure><video controls playsinline muted preload="none" poster="/static/drummer-night.png"
           src="/static/drummer-start.mp4" aria-label="只给首帧的试片"></video>
          <figcaption><a href="/static/drummer-start.mp4" download>下载 A · 单首帧</a>
          <p>约 1 秒抬眼，转头幅度大，约 3 秒下巴已经抬起。</p></figcaption></figure>
        <figure><video controls playsinline muted preload="none" poster="/static/drummer-up.png"
           src="/static/drummer-pair.mp4" aria-label="给首尾帧的试片"></video>
          <figcaption><a href="/static/drummer-pair.mp4" download>下载 B · 首尾帧</a>
          <p>约 1.5 秒眨眼，约 2 秒转动视线，头跟得比较慢。</p></figcaption></figure>
      </div>
      <div class="take-actions" hidden>
        <button class="btn" type="button" data-both>同步看前 5 秒</button>
        <button class="btn" type="button" data-at="1.5">停在 1.5 秒</button>
        <button class="btn" type="button" data-at="3">停在 3 秒</button>
        <button class="btn" type="button" data-at="5">停在 5 秒</button>
      </div>
      <p class="take-help" role="status" hidden>请分别点视频播放，或下载原片对照。</p>
    </section>"""


def render(body):
    return (body.replace("<!-- video-menu -->", menu())
            .replace("<!-- frame-kit -->", kit())
            .replace("<!-- two-takes -->", takes()))
