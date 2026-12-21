"""Foyege studies in reading order. The copyable directions are editorial adaptations.

Each row contains a stable key, title, visible effect, evidence and technique,
directions, troubleshooting, then an ordered path through the original lessons.
Bare fragments belong to the case page. The same paths power return links.
"""

SCENES = (
    (
        "turn", "车窗边的五秒转脸",
        "从侧脸转到正脸，五官不变，脸上的亮面随角度变化。",
        "弗曳哥演示用 Seedance 2.5 全能参考，16:9、720P、5 秒。把人像设为人物参考。下面的秒数是动作计划，剪辑时以实际画面为准。",
        "车内近景，沿用参考人物。到 2.30 秒，她从窗外看向镜头，眼先动，头再跟上。到 3.70 秒，低头笑，右手把头发别到耳后。到 5.00 秒，抬眼望回窗外。光从左窗照入，转向镜头时颧骨上的亮面收窄，转回时又亮起来。",
        "头转得太急，先删掉拨发。脸忽明忽暗，保留动作，只改窗光方向。",
        (
            ("写出皮肤明暗", "/watch/foyege/#skin"),
            ("人物参考还是首帧", "/guides/image-to-video/#samples"),
            ("绑定参考图", "/guides/seedance-image-to-video/#reference"),
            ("分秒安排动作", "/watch/foyege/#turn"),
            ("对照三帧查换脸", "#first-take"),
        ),
    ),
    (
        "casting", "马尔芙的选角",
        "同一张脸，既能当面刁难哈利，也能在远处默默关心他。",
        "弗曳哥在采访中说，他比较了十几个写实版本，避开过于凌厉的长相。选图时把中性照裁到同样大小，再让每张脸各演一次躲闪和回望。",
        "沿用定妆照，正面平视近景，柔光从同一侧照入。保持眼距、鼻梁、下颌和发型。用同一构图出两张图。一张垂眼避开对方的视线，一张含笑抬眼看向对方。",
        "一笑就像换了人，先对齐两张图的眼睛。下巴变尖了，就从中性照重做笑脸。",
        (
            ("定角色反差", "#casting"),
            ("比较候选脸", "/guides/character-design/#audition"),
            ("调整人像质感", "/watch/foyege/#panel"),
            ("换装后核对五官", "/guides/character-design/#costume"),
            ("补齐转脸角度", "/watch/foyege/#faces"),
        ),
    ),
    (
        "snow", "雪地与人群里的两次转焦",
        "第一次观众比哈利早看见她，第二次观众跟着他的视线找到她。",
        "看第三集的两次转焦。约 02:04，秋张还在说话，石栏后的马尔芙已经清晰。约 04:27，哈利先抬眼，约 04:31 焦点才移到人群中的她。",
        ("雪地。两张侧脸分列左右，中央露出石栏。拒绝邀舞的话音未落，前景变虚，焦点移到石栏后的女孩。下一镜男孩才抬头。",
         "人群中。眼镜近景，男孩先抬眼再转头，镜框渐虚，焦点落在人群中女孩的脸上。"),
        "女孩被挡住，先拉开前景两张脸。她一开始就很清楚，补写转焦前的虚影和触发转焦的那句台词。",
        (
            ("画出前后景", "#shot-lab"),
            ("先让观众看见", "/watch/foyege/#film"),
            ("跟着视线找人", "/watch/foyege/#compare"),
            ("核对原片时间线", "#snow"),
            ("下载分镜表", "/templates/vertical-drama-script/#storyboard"),
        ),
    ),
    (
        "blocking", "六人客厅绕拍",
        "镜头绕过沙发，画面左右变了，六个人还在原位。",
        "照弗曳哥的站位演示，画张俯视图，标上家具和 C1 到 C6。用 @ 逐个选中对应的人物图。俯视图定位置，每个镜头单写机位、朝向和焦点。",
        "按俯视图安排初始位置。C2 站在小书桌旁，C3 穿蓝西服坐在棕色单椅上。镜头绕过沙发，壁炉逐渐入画，焦点始终跟着 C3。六人留在原位。",
        "开头就坐错人，查编号。绕拍中途才换位，检查遮挡，删掉把人固定在画面左边或右边的指令。",
        (
            ("画站位图", "#layout"),
            ("关联人物编号", "/watch/foyege/#blocking"),
            ("写过肩镜头", "#camera-move"),
            ("排查站位互换", "/guides/seedance-multi-shot-tested/#part-4"),
        ),
    ),
    (
        "ball", "舞会预告里的第三只手",
        "先让人看懂邀舞被打断，再让人猜是谁伸了手。",
        "预告在约 01:45 处切黑，近两秒后才露脸。哈利先道歉，停顿后才说她是自己的舞伴。最后给女孩的目光，在她回答之前结束预告。",
        "手部特写。绣花手套落进白袖口伸来的手心。另一只黑手套从右压下，接触那一帧落重响，切黑近两秒。亮起后给男孩的脸。道歉，停顿，说出舞伴关系。切女孩的目光，在她开口前结束。",
        "观众没看懂谁打断了谁，保留两只手先搭上的画面。来人过早被认出，把露脸镜头移到黑场后。",
        (
            ("让重响对准动作", "#rushes"),
            ("用黑场藏住身份", "/watch/foyege/#ball"),
            ("逐秒看原片剪法", "#ball"),
            ("改成短剧开场", "/guides/short-drama-hooks/#part-3"),
        ),
    ),
)
