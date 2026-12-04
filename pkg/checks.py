# -*- coding: utf-8 -*-
"""本单 17 条断言。断言名带 [ACn] 锚点，便于与工单原文逐条对齐。

数量期望值一律用**硬编码字面量**（7 / 18 / 2 / 3 / 7 / 3），不读 engine.COUNTS——
否则把泳道删掉一条时 COUNTS 跟着变，两边仍然相等，变异静默通过（#2716/#2654 都踩过）。
"""
import os
import re
import xml.dom.minidom as MD

import engine as E
from kitlib.checks import check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")


def rd(n):
    return open(os.path.join(DOCS, n), encoding="utf-8").read()


def main():
    # ---------- AC1 泳道 ≥7、步骤 ≥18、两个排他网关、三个提醒定时事件 ----------
    # 硬编码期望，不读 E.COUNTS
    WANT_LANES, WANT_STEPS, WANT_GW, WANT_TM = 7, 18, 2, 3
    lanes_doc = [x for x in E.LANES]
    biz = [x for x in E.STEPS if x[3] in ("task", "end")]
    gw = [x for x in E.STEPS if x[3] == "gateway"]
    tm = [x for x in E.STEPS if x[3] == "timer"]
    check("[AC1] V01 岗位泳道恰 %d 条（实测 %d）" % (WANT_LANES, len(lanes_doc)),
          len(lanes_doc) == WANT_LANES, "实测 %d 条：%s"
          % (len(lanes_doc), [n for _l, n in lanes_doc]))
    check("[AC1] V02 业务步骤恰 %d 个（实测 %d）" % (WANT_STEPS, len(biz)),
          len(biz) == WANT_STEPS, "实测 %d 个：%s" % (len(biz), [x[0] for x in biz]))
    check("[AC1] V03 排他网关恰 %d 个且为审批 G01 与报名 G02" % WANT_GW,
          len(gw) == WANT_GW and [x[0] for x in gw] == ["G01", "G02"]
          and all("排他" in x[1] for x in gw),
          "实测 %s" % [(x[0], x[1]) for x in gw])
    check("[AC1] V04 提醒定时事件恰 %d 个且为活动前 3 天 / 1 天 / 2 小时" % WANT_TM,
          len(tm) == WANT_TM
          and [x[0] for x in tm] == ["T01", "T02", "T03"]
          and all("活动前" in x[1] for x in tm),
          "实测 %s" % [(x[0], x[1]) for x in tm])

    # ---------- AC2 报名状态枚举 7 个，每条流转写明触发条件 ----------
    se = E.STATUS_ENUM
    check("[AC2] V05 报名状态恰 7 个（实测 %d）" % len(se), len(se) == 7,
          "实测 %d 个：%s" % (len(se), [b for _a, b, _c in se]))
    empty = [a for a, _b, c in se if not str(c).strip()]
    detail = [a for a, _b, c in se if len(str(c).strip()) < 8]
    check("[AC2] V06 每条状态都写明触发条件（非空且不少于 8 字，实测最短 %d 字）"
          % min(len(c) for _a, _b, c in se), not empty and not detail,
          "空条件 %s / 过短 %s" % (empty or "无", detail or "无"))

    # ---------- AC3 AI 草稿步骤连到「复核队列」，且标注不得直接对外发送 ----------
    a01 = E.STEP_BY_ID["A01"]
    a02 = E.STEP_BY_ID["A02"]
    check("[AC3] V07 AI 生成草稿的步骤（A01）出边必须指向复核队列节点 A02",
          a01[4] == ["A02"], "实测 A01 后继 = %s" % (a01[4],))
    check("[AC3] V08 复核队列节点名称含「复核队列」，且其出口是运营确认节点 A03",
          "复核队列" in a02[1] and a02[4] == ["A03"],
          "A02 名称 = %r / 后继 = %s" % (a02[1], a02[4]))
    note_txt = (a01[5] or "") + "|" + (a02[5] or "") + "|" + (E.STEP_BY_ID["A03"][5] or "")
    check("[AC3] V09 A01/A02/A03 三处标注中必须出现「不得直接对外发送」",
          "不得直接对外发送" in note_txt, "三处标注 = %r" % note_txt)

    # ---------- AC4 闭门会保密规则 ≥3 条，并在图中对应步骤处标注 ----------
    sec = E.SECRECY
    check("[AC4] V10 闭门会保密规则恰 3 条（实测 %d）" % len(sec), len(sec) == 3,
          "实测 %s" % [(a, b) for a, b, _c, _d, _e in sec])
    bad = []
    for code, _n, _d, steps, _p in sec:
        if not steps:
            bad.append(code + "(无标注步骤)")
            continue
        miss = [s for s in steps if s not in E.STEP_BY_ID]
        if miss:
            bad.append(code + "(标注到不存在的步骤 %s)" % miss)
    check("[AC4] V11 每条保密规则都标注到真实存在的步骤上", not bad,
          "不合规 %s" % (bad or "无（%s）" % {c: s for c, _n, _d, s, _p in sec}))

    # 硬编码「哪条规则必须标注在哪几个步骤上」：只判「标注到存在的步骤」会漏掉
    # 「少标一处」这类缺陷（M11 实测漏抓：C1 从 S06+S07 撤掉 S07 后仍全绿）。
    WANT_MARK = {"C1": ["S06", "S07"], "C2": ["S12"], "C3": ["S12", "A03"]}
    got_mark = {c: list(s) for c, _n, _d, s, _p in sec}
    diff_mark = {k: (v, got_mark.get(k)) for k, v in WANT_MARK.items() if got_mark.get(k) != v}
    check("[AC4] V11b 三条保密规则的标注位置与硬编码期望逐条相同（C1→S06+S07、C2→S12、C3→S12+A03）",
          not diff_mark, "不一致 %s" % (diff_mark or "无"))

    # ---------- 结构类 ----------
    reach = E.reachable()
    check("[结构] V12 从 S01 出发可达全部 %d 个节点（无孤儿、无不可达）" % len(E.STEP_BY_ID),
          reach == set(E.STEP_BY_ID),
          "可达 %d / 共 %d，未可达 %s" % (len(reach), len(E.STEP_BY_ID),
                                        sorted(set(E.STEP_BY_ID) - reach) or "无"))

    xmlp = os.path.join(DOCS, "activity_flow.drawio")
    try:
        dom = MD.parse(xmlp)
        cells = dom.getElementsByTagName("mxCell")
        n_vert = sum(1 for c in cells if c.getAttribute("vertex") == "1")
        n_edge = sum(1 for c in cells if c.getAttribute("edge") == "1")
        okxml = True
    except Exception as ex:
        n_vert = n_edge = -1
        okxml = False
        print("[detail] drawio 解析失败：%s" % ex)
    want_vert = len(E.LANES) + len(E.STEPS)
    check("[结构] V13 drawio 源文件合法，顶点数与边数与引擎一致（%d 顶点 / %d 边）"
          % (want_vert, len(E.edges())),
          okxml and n_vert == want_vert and n_edge == len(E.edges()),
          "实测 %d 顶点 / %d 边（期望 %d / %d）"
          % (n_vert, n_edge, want_vert, len(E.edges())))

    png = os.path.join(DOCS, "activity_flow.png")
    uniq, dark_ok, node_ok = 0, False, 0
    try:
        import numpy as np
        from PIL import Image
        im = Image.open(png).convert("RGB")
        arr = np.asarray(im)
        uniq = len(np.unique(arr.reshape(-1, 3), axis=0))
        dark = (arr.mean(axis=2) < 120)
        dark_ok = 0.2 < 100.0 * dark.mean() < 8.0
        # 每个节点框内都要有文字（暗像素 > 0.5%）
        W, H = im.size
        ncol = max(c for c, _r in E.LAYOUT.values()) + 1
        sx = W / ((110 + 40 + ncol * 200) / 100.0)
        sy = H / ((len(E.LANES) * 120 + 60) / 100.0)
        for sid in E.STEP_BY_ID:
            col, row = E.LAYOUT[sid]
            x0 = int((110 + 40 + col * 200) * sx / 100.0)
            y0 = int((30 + row * 120 + 25) * sy / 100.0)
            x1 = int((110 + 40 + col * 200 + 160) * sx / 100.0)
            y1 = int((30 + row * 120 + 95) * sy / 100.0)
            sub = arr[max(0, y0):y1, max(0, x0):x1]
            if sub.size and 100.0 * (sub.mean(axis=2) < 120).mean() > 0.5:
                node_ok += 1
    except Exception as ex:
        print("[detail] PNG 分析失败：%s" % ex)
    check("[结构] V14 PNG 真实渲染：唯一色数 >100、暗像素占比在 0.2%%~8%%，且 %d/%d 个节点框内都有文字"
          % (node_ok, len(E.STEP_BY_ID)),
          uniq > 100 and dark_ok and node_ok == len(E.STEP_BY_ID),
          "唯一色数 %d / 暗像素合规 %s / 有字节点 %d" % (uniq, dark_ok, node_ok))

    segs = [f for f in os.listdir(os.path.join(DOCS, "shots")) if f.endswith(".png")] \
        if os.path.isdir(os.path.join(DOCS, "shots")) else []
    check("[结构] V15 分段放大图齐备（4 张，供看清单个节点文字）", len(segs) == 4,
          "实测 %d 张：%s" % (len(segs), sorted(segs)))

    pdfp = os.path.join(DOCS, "activity_flow.pdf")
    txt = ""
    try:
        from pypdf import PdfReader
        txt = "".join((pg.extract_text() or "") for pg in PdfReader(pdfp).pages)
    except Exception as ex:
        txt = "ERR %s" % ex
    keys = ["活动全流程泳道图", "报名状态", "提醒节奏", "闭门会保密规则", "复核队列"]
    hit = [k for k in keys if k in txt]
    check("[结构] V16 PDF 文本层可提取中文与关键小节（%d/%d 命中）" % (len(hit), len(keys)),
          len(hit) >= 4, "命中 %s / 提取 %d 字" % (hit, len(txt)))

    WANT_REMIND = [("R1", "T01", "活动前 3 天", -72), ("R2", "T02", "活动前 1 天", -24),
                   ("R3", "T03", "活动前 2 小时", -2)]
    got_r = [(a, b, c2, d) for a, b, c2, d, _e, _f in E.REMIND]
    check("[结构] V18 提醒节奏表的三个时点与相对小时数与硬编码期望逐条相同",
          got_r == WANT_REMIND, "不一致 %s" % ([x for x, y in zip(got_r, WANT_REMIND) if x != y] or "无"))

    ext = 0
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".pytest_cache", "report")]
        for f in files:
            if f.endswith((".html", ".csv", ".md", ".json", ".drawio")):
                t2 = open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
                ext += len(re.findall(r'(?:src|href)="https?://', t2))
    check("[结构] V17 交付树内无外链、无境外 SDK", ext == 0, "外链命中 %d 处" % ext)
