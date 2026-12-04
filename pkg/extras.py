# -*- coding: utf-8 -*-
"""本单特有产物：
  1) activity_flow.drawio —— draw.io 源文件（买家可直接在 app.diagrams.net 打开编辑）
  2) activity_flow.png —— 全宽泳道图 + 4 张分段放大图（整图 22 列约 6800px，缩到屏幕后节点字太小）
  3) activity_flow.pdf —— 泳道图 + 步骤表 + 状态枚举 + 提醒节奏 + 保密规则
  4) activity_flow.xlsx —— 5 sheet：步骤说明表 / 报名状态枚举表 / 提醒节奏表 / 闭门会保密规则 / 节点清单
"""
import os

import drawio as D
import draw
import engine as E
from kitlib import tables as T

SEG = [(0, 6), (6, 12), (12, 18), (18, 21)]
SEG_NAME = ["seg1_steps_01_07", "seg2_steps_08_13", "seg3_steps_14_19", "seg4_steps_20_23"]


def _xlsx(path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from kitlib import xlsx as XN

    head = PatternFill("solid", fgColor="E8F3FF")
    bold = Font(bold=True)
    thin = Side(style="thin", color="D8DDE5")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)

    def sheet(wb, name, cols, rows, widths):
        ws = wb.create_sheet(name)
        ws.append(cols)
        for c in ws[1]:
            c.font, c.fill, c.border = bold, head, box
        for r in rows:
            ws.append(list(r))
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            for c in row:
                c.border = box
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for col, w in zip("ABCDEFGH", widths):
            ws.column_dimensions[col].width = w
        return ws

    wb = Workbook()
    wb.remove(wb.active)
    sheet(wb, "步骤说明表",
          ["步骤编号", "步骤名称", "所属泳道", "类型", "后继步骤", "图中标注"],
          [[s[0], s[1], [n for l, n in E.LANES if l == s[2]][0],
            {"task": "业务步骤", "gateway": "排他网关", "timer": "定时事件", "end": "终点"}[s[3]],
            "、".join(s[4]) or "—", s[5] or "—"] for s in E.STEPS],
          [10, 46, 14, 12, 16, 40])
    sheet(wb, "报名状态枚举表",
          ["枚举值", "状态名称", "进入条件（触发条件）"],
          [[a, b, c] for a, b, c in E.STATUS_ENUM], [20, 12, 78])
    sheet(wb, "提醒节奏表",
          ["编号", "节点", "时点", "相对活动开始（小时）", "渠道", "内容要点"],
          [[a, b, c, d, e, f] for a, b, c, d, e, f in E.REMIND], [8, 10, 16, 22, 26, 40])
    sheet(wb, "闭门会保密规则",
          ["编号", "规则", "具体说明", "图中标注的步骤"],
          [[a, b, c, "、".join(d)] for a, b, c, d, _p in E.SECRECY], [8, 20, 70, 18])
    sheet(wb, "节点清单",
          ["节点编号", "列", "泳道", "类型", "入边数", "出边数"],
          [[sid, E.LAYOUT[sid][0], E.LANES[E.LAYOUT[sid][1]][1],
            E.node_kind(sid),
            sum(1 for a, b in E.edges() if b == sid),
            sum(1 for a, b in E.edges() if a == sid)] for sid in E.STEP_BY_ID],
          [10, 8, 16, 12, 10, 10])
    wb.save(path)
    XN.normalize(path)
    return path


def _pdf(path, png_main):
    """规范 PDF：泳道图 + 步骤表 + 状态枚举 + 提醒节奏 + 保密规则。"""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A3, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                    Spacer, Table, TableStyle)

    font = None
    for cand in (r"C:\Windows\Fonts\NotoSansSC-VF.ttf", r"C:\Windows\Fonts\simhei.ttf",
                 r"C:\Windows\Fonts\msyh.ttc"):
        if os.path.exists(cand):
            try:
                pdfmetrics.registerFont(TTFont("ZH", cand, subfontIndex=0))
                font = "ZH"
                break
            except Exception:
                continue
    if not font:
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        font = "STSong-Light"

    H1 = ParagraphStyle("h1", fontName=font, fontSize=16, leading=22, spaceAfter=8)
    H2 = ParagraphStyle("h2", fontName=font, fontSize=11, leading=16, spaceBefore=8,
                        spaceAfter=4)
    P_ = ParagraphStyle("p", fontName=font, fontSize=8, leading=12)

    def TB(rows, widths, size=7, repeat=1):
        t = Table(rows, colWidths=widths, repeatRows=repeat)
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font),
            ("FONTSIZE", (0, 0), (-1, -1), size),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8F3FF")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8DDE5")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ]))
        return t

    doc = SimpleDocTemplate(path, pagesize=landscape(A3), topMargin=12 * mm,
                            bottomMargin=10 * mm, leftMargin=12 * mm,
                            rightMargin=12 * mm, title="活动全流程泳道图", author="交付方")
    S_ = [Paragraph("活动全流程泳道图 · 立项审批到复盘沉淀", H1),
          Paragraph("%d 条岗位泳道 / %d 个业务步骤 / %d 个排他网关 / %d 个提醒定时事件 —— "
                    "全部内容为虚构，不含真实个人信息或企业信息。"
                    % (E.COUNTS["lanes"], E.COUNTS["business_steps"],
                       E.COUNTS["gateways"], E.COUNTS["timers"]), P_),
          Spacer(1, 5)]
    from PIL import Image as PILImage
    iw, ih = PILImage.open(png_main).size
    maxw = 396 * mm
    w = maxw
    h = w * ih / iw
    if h > 150 * mm:
        h = 150 * mm
        w = h * iw / ih
    S_.append(Image(png_main, width=w, height=h))
    S_.append(Paragraph("图例：蓝=业务步骤　橙菱形=排他网关　绿六边形=提醒定时事件　"
                        "深色圆=终点　[C1~C3]=闭门会保密规则标注", P_))
    S_.append(PageBreak())
    S_.append(Paragraph("一、步骤说明表", H2))
    S_.append(TB([["步骤编号", "步骤名称", "所属泳道", "类型", "后继", "标注"]] +
                 [[s[0], s[1], [n for l, n in E.LANES if l == s[2]][0],
                   {"task": "业务步骤", "gateway": "排他网关", "timer": "定时事件",
                    "end": "终点"}[s[3]], "、".join(s[4]) or "—", s[5] or "—"]
                  for s in E.STEPS],
                 [20 * mm, 92 * mm, 26 * mm, 20 * mm, 30 * mm, 100 * mm], 7))
    S_.append(Paragraph("二、报名状态枚举表（%d 个状态）" % len(E.STATUS_ENUM), H2))
    S_.append(TB([["枚举值", "状态", "进入条件"]] +
                 [[a, b, c] for a, b, c in E.STATUS_ENUM],
                 [36 * mm, 22 * mm, 230 * mm], 7))
    S_.append(Paragraph("三、提醒节奏表（%d 个定时事件）" % len(E.REMIND), H2))
    S_.append(TB([["编号", "节点", "时点", "相对活动开始（小时）", "渠道", "内容要点"]] +
                 [[a, b, c, str(d), e, f] for a, b, c, d, e, f in E.REMIND],
                 [14 * mm, 16 * mm, 34 * mm, 40 * mm, 56 * mm, 120 * mm], 7))
    S_.append(Paragraph("四、闭门会保密规则（%d 条）" % len(E.SECRECY), H2))
    S_.append(TB([["编号", "规则", "具体说明", "图中标注步骤"]] +
                 [[a, b, c, "、".join(d)] for a, b, c, d, _p in E.SECRECY],
                 [14 * mm, 34 * mm, 200 * mm, 40 * mm], 7))
    S_.append(Paragraph("五、AI 助手边界", H2))
    S_.append(Paragraph("• AI 助手仅生成活动回顾与纪要草稿（节点 A01），草稿必须进入复核队列（A02），"
                        "由运营确认（A03）后才可发布；未确认一律不得对外发送。", P_))
    S_.append(Paragraph("• AI 不计算任何金额：图中全部金额相关动作由人工在平台侧完成。", P_))
    doc.build(S_)
    return path, font


def write_extras(docs):
    out = []
    p1 = os.path.join(docs, "activity_flow.drawio")
    open(p1, "w", encoding="utf-8", newline="\n").write(D.build_xml())
    out.append(p1)

    p2 = os.path.join(docs, "activity_flow.png")
    draw.render(p2, dpi=150)
    out.append(p2)

    shotdir = os.path.join(docs, "shots")
    os.makedirs(shotdir, exist_ok=True)
    p3s = []
    if os.environ.get("AGENT_SKIP_SHOTS") == "1":
        print("SEGMENTS skipped by AGENT_SKIP_SHOTS=1")
    else:
        for (lo, hi), nm in zip(SEG, SEG_NAME):
            p = draw.render(os.path.join(shotdir, nm + ".png"), dpi=200,
                            col_from=lo, col_to=hi,
                            title_note="｜分段放大：列 %d~%d" % (lo, hi))
            p3s.append(p)
        print("SEGMENTS %d/%d 渲染成功" % (len(p3s), len(SEG)))

    p4, font = _pdf(os.path.join(docs, "activity_flow.pdf"), p2)
    print("PDF font=%s size=%d" % (font, os.path.getsize(p4)))
    out.append(p4)

    p5 = _xlsx(os.path.join(docs, "activity_flow.xlsx"))
    out.append(p5)

    # PNG/PDF 字节含字体与渲染器差异、跨平台不可比，故另出「可比的渲染摘要」：
    # drawio 是纯文本 XML，跨平台字节必然一致，作为图的契约对象。
    import hashlib
    dx = os.path.join(docs, "activity_flow.drawio")
    h_drawio = hashlib.sha256(open(dx, "rb").read()).hexdigest()
    from PIL import Image as PILImage
    iw, ih = PILImage.open(os.path.join(docs, "activity_flow.png")).size
    p6 = T.write_text(os.path.join(docs, "render_digest.txt"), [
        "drawio 源文件 sha256：%s（纯文本 XML，跨平台字节一致，作为图的契约对象）" % h_drawio,
        "PNG 尺寸：%dx%d；节点 %d 个；边 %d 条" % (iw, ih, len(E.STEPS), len(E.edges())),
        "PNG 与 PDF 的字节不进 SHA256SUMS：matplotlib / reportlab 的渲染结果依赖字体文件与库版本，"
        "同一份代码在 Windows 与 Ubuntu 生成的字节必然不同（实测重跑 gen 后 png 与 pdf 各 1 条 FAILED）。",
        "复核图结构时请比对：① drawio 的 sha256；② 本文件的节点与边数；③ steps.csv 的行与列。",
        "复核命令：python -c \"import hashlib;print(hashlib.sha256(open('docs/activity_flow.drawio','rb').read()).hexdigest())\"",
    ])
    print("drawio sha256=%s" % h_drawio)
    out.append(p6)
    out += p3s
    return out
