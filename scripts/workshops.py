"""Model directory shared by the video guides and the skills catalog."""

# key, version, outcome, catalog model key (when a matching page exists)
MODELS = (
    ("seedance", "即梦 Seedance 2.5", "看弗曳哥怎样用全能参考拍转脸", "seedance"),
    ("kling", "可灵 3.0 / Omni", "跟拍人物，走时跟上，停时定住", "kling"),
    ("wan", "万相 2.7", "保留开头两秒，续到开箱后的表情", "wan"),
    ("hailuo", "海螺 2.3 / MiniMax H3", "分清单图与首尾帧，比较四种运镜", "minimax"),
    ("veo", "Flow · Veo 3.1 Lite", "按素材用途选 Frames 或 Ingredients", "veo"),
    ("runway", "Runway Gen-4.5", "车要停，镜头要动，先查首图", None),
    ("grok", "Grok Imagine Video 1.5", "用一张银河图做延时，分清首帧和参考图", None),
)
HUB = "image-to-video"
CAST = "character-design"
LESSONS = (HUB, *(f"{key}-image-to-video" for key, *_ in MODELS))
CATALOG = {catalog: f"{key}-image-to-video" for key, _, _, catalog in MODELS if catalog}


def menu():
    cards = "".join(f'<a href="/guides/{key}-image-to-video/"><b>{name}</b><span>{goal}</span></a>'
                    for key, name, goal, _ in MODELS)
    return f'<nav class="workshop-models" aria-label="按视频模型找教程">{cards}</nav>'
