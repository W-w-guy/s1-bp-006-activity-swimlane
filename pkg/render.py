# -*- coding: utf-8 -*-
"""规则说明 Markdown：泳道与步骤总表、状态枚举、提醒节奏、保密规则、AI 边界。"""
import engine as E
from kitlib import tables as T


def md_head():
    L = ["# 活动全流程泳道图 · 步骤说明（全部内容为虚构）", "",
         "> 配套文件：`activity_flow.drawio`（draw.io 源文件，可直接在 app.diagrams.net 打开编辑）、"
         "`activity_flow.png`（全宽泳道图）、`activity_flow.pdf`（含各表）、"
         "`activity_flow.xlsx`（步骤表 / 状态枚举 / 提醒节奏 / 保密规则 / 节点清单）、"
         "`shots/`（分段放大图，整图 %d 列较宽，分段便于看清单个节点）。" % (max(c for c, _r in E.LAYOUT.values()) + 1), "",
         "## 一、规模（与工单逐条对齐）", ""]
    L += T.kv_table([
        ("岗位泳道", "%d 条：%s" % (E.COUNTS["lanes"], " / ".join(n for _l, n in E.LANES))),
        ("业务步骤", "%d 个" % E.COUNTS["business_steps"]),
        ("排他网关", "%d 个（审批 / 报名）" % E.COUNTS["gateways"]),
        ("提醒定时事件", "%d 个（活动前 3 天 / 1 天 / 2 小时）" % E.COUNTS["timers"]),
        ("图上节点合计", "%d 个（含网关与定时事件）" % E.COUNTS["nodes"]),
        ("报名状态", "%d 个" % E.COUNTS["statuses"]),
        ("闭门会保密规则", "%d 条" % E.COUNTS["secrecy"]),
    ])
    L += ["", "## 二、流程总览（Mermaid，与 drawio 同一份节点与边）", ""]
    L += ["```mermaid", "flowchart TD"]
    for lid, lname in E.LANES:
        L.append('  subgraph %s["%s"]' % (lid, lname))
        for s in E.STEPS:
            if s[2] == lid:
                L.append('    %s["%s"]' % (s[0], s[0]))
        L.append("  end")
    for a, b in E.edges():
        L.append("  %s --> %s" % (a, b))
    L += ["```", ""]
    L += ["## 三、步骤说明表", ""]
    L += T.grid(["步骤", "名称", "泳道", "类型", "后继", "标注"],
                [[s[0], s[1], [n for l, n in E.LANES if l == s[2]][0],
                  {"task": "业务步骤", "gateway": "排他网关", "timer": "定时事件",
                   "end": "终点"}[s[3]], "、".join(s[4]) or "—", s[5] or "—"]
                 for s in E.STEPS])
    L += [""]
    return L


def md_section(s):
    sid, name, lane, kind, nxt, note = s
    L = ["## %s %s" % (sid, name), "",
         "- 所属泳道：**%s**" % [n for l, n in E.LANES if l == lane][0],
         "- 节点类型：**%s**" % {"task": "业务步骤", "gateway": "排他网关",
                              "timer": "提醒定时事件", "end": "终点"}[kind],
         "- 后继：%s" % ("、".join(nxt) if nxt else "无（终点）")]
    if note:
        L += ["- 标注：%s" % note]
    marks = [(c, n) for c, n, _d, st, _p in E.SECRECY if sid in st]
    if marks:
        L += ["- 保密标注：%s" % "；".join("%s %s" % (c, n) for c, n in marks)]
    L += [""]
    return L
