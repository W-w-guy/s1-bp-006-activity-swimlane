# -*- coding: utf-8 -*-
"""用 matplotlib 渲染泳道图 PNG。与 drawio 共用 engine.LAYOUT 同一份布局。

不用 PIL 手绘：泳道框、菱形网关、六边形定时事件、折线箭头与文字避让都要真渲染，
matplotlib 的 patches + annotate 够用且产物可复现（固定 DPI、固定尺寸、无随机）。
"""
import os

import engine as E

FONT_CANDIDATES = [r"C:\Windows\Fonts\simhei.ttf",
                   r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
                   r"C:\Windows\Fonts\msyh.ttc",
                   "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                   "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]

COL_W, NODE_W, NODE_H, LANE_H = 200, 160, 70, 120
LANE_LABEL_W = 110
STYLE = {
    "task": ("#E8F3FF", "#0052D9"),
    "gateway": ("#FFF1E9", "#ED7B2F"),
    "timer": ("#E8F7EE", "#2E9E5B"),
    "end": ("#F2F3F5", "#333B47"),
}


def _font():
    from matplotlib.font_manager import FontProperties
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return FontProperties(fname=p)
            except Exception:
                continue
    return None


def render(path, dpi=150, col_from=None, col_to=None, title_note=""):
    """渲染泳道图。

    col_from / col_to 给定时只渲染这几列（用于出「分段放大图」，让节点文字在
    缩放到屏幕尺寸后仍然可读——整图 22 列约 4500px 宽，缩到 1600px 显示时
    6pt 中文只有 3px 高，等于看不见）。
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
    fp = _font()
    all_cols = sorted({c for c, _r in E.LAYOUT.values()})
    lo = all_cols[0] if col_from is None else col_from
    hi = all_cols[-1] if col_to is None else col_to
    ncol = hi - lo + 1
    nrow = len(E.LANES)
    W = (LANE_LABEL_W + 40 + ncol * COL_W) / 100.0
    H = (nrow * LANE_H + 60) / 100.0
    fig = plt.figure(figsize=(W, H), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ax.invert_yaxis()
    fig.patch.set_facecolor("#FFFFFF")

    def F(sz):
        return dict(fontproperties=fp, fontsize=sz)

    # 泳道
    for i, (lid, lname) in enumerate(E.LANES):
        y = (30 + i * LANE_H) / 100.0
        h = LANE_H / 100.0
        ax.add_patch(Rectangle((10 / 100.0, y), (LANE_LABEL_W - 20) / 100.0, h,
                               facecolor="#F2F3F5", edgecolor="#C3CAD4", lw=0.8))
        ax.text(10 / 100.0 + (LANE_LABEL_W - 20) / 200.0, y + h / 2, lname,
                ha="center", va="center", **F(9), color="#333B47")
        ax.add_patch(Rectangle((LANE_LABEL_W / 100.0, y),
                               W - LANE_LABEL_W / 100.0 - 0.1, h,
                               facecolor="#FAFBFC", edgecolor="#C3CAD4", lw=0.8))

    def center(sid):
        col, row = E.LAYOUT[sid]
        cx = (LANE_LABEL_W + 40 + (col - lo) * COL_W + NODE_W / 2) / 100.0
        cy = (30 + row * LANE_H + LANE_H / 2) / 100.0
        return cx, cy

    def box_of(sid):
        col, row = E.LAYOUT[sid]
        x = (LANE_LABEL_W + 40 + (col - lo) * COL_W) / 100.0
        y = (30 + row * LANE_H + (LANE_H - NODE_H) / 2) / 100.0
        return x, y, NODE_W / 100.0, NODE_H / 100.0

    # 箭头（先画，压在节点下）
    for a, b in E.edges():
        if not (lo <= E.LAYOUT[a][0] <= hi and lo <= E.LAYOUT[b][0] <= hi):
            continue
        ax_, ay_ = center(a)
        bx_, by_ = center(b)
        ax0, ay0, aw, ah = box_of(a)
        bx0, by0, bw, bh = box_of(b)
        start = (ax0 + aw, ay_ + ah / 2)
        end = (bx0, by_ + bh / 2)
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=8,
                                     color="#5A6474", lw=0.9,
                                     connectionstyle="angle,angleA=0,angleB=90,rad=0"))
        if E.is_gateway(a):
            idx = E.STEP_BY_ID[a][4].index(b)
            br = (["自动通过", "需审核", "已满进候补"] if a == "G02" else ["分支一", "分支二"])
            if idx < len(br):
                mx = (start[0] + end[0]) / 2
                ax.text(mx, (ay_ + ah / 2 + by_ + bh / 2) / 2 - 0.08, br[idx],
                        ha="center", va="bottom", **F(6), color="#B2551F")

    # 节点
    for sid in E.STEP_BY_ID:
        if not (lo <= E.LAYOUT[sid][0] <= hi):
            continue
        kind = E.node_kind(sid)
        fc, ec = STYLE[kind]
        cx, cy = center(sid)
        x, y, w, h = box_of(sid)
        if kind == "gateway":
            ax.add_patch(Polygon([[cx, y], [x + w, cy], [cx, y + h], [x, cy]],
                                 closed=True, facecolor=fc, edgecolor=ec, lw=1.0))
        elif kind == "timer":
            ax.add_patch(Polygon([[x + w * 0.18, y], [x + w * 0.82, y], [x + w, cy],
                                  [x + w * 0.82, y + h], [x + w * 0.18, y + h], [x, cy]],
                                 closed=True, facecolor=fc, edgecolor=ec, lw=1.0))
        elif kind == "end":
            ax.add_patch(plt.Circle((cx, cy), min(w, h) / 2 * 0.92, facecolor=fc,
                                    edgecolor=ec, lw=1.0))
        else:
            ax.add_patch(FancyBboxPatch((x, y), w, h,
                                        boxstyle="round,pad=0,rounding_size=0.06",
                                        facecolor=fc, edgecolor=ec, lw=1.0))
        name = "%s %s" % (sid, E.step_name(sid))
        lines = [name[i:i + 11] for i in range(0, len(name), 11)] or [name]
        marks = [c for c, n, _d, st, _p in E.SECRECY if sid in st]
        txt = "\n".join(lines[:4] + ([" ".join("[%s]" % c for c in marks)] if marks else []))
        ax.text(cx, cy, txt, ha="center", va="center", **F(7.2), color="#1F2329",
                linespacing=1.3)

    ax.text(0.02, 0.012,
            "图例：蓝=业务步骤　橙菱形=排他网关　绿六边形=提醒定时事件　深色圆=终点　"
            "[C1~C3]=闭门会保密规则标注　　全部内容为虚构　" + title_note,
            ha="left", va="bottom", **F(6), color="#646A73")
    fig.savefig(path, dpi=dpi, facecolor="#FFFFFF")
    plt.close(fig)
    return path
