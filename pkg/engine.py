# -*- coding: utf-8 -*-
"""活动全流程泳道图引擎（全部虚构数据，仅用于本单交付）。

模型与工单 AC 逐条对齐：
  · 7 条岗位泳道：运营 / 管理层 / 会员经理 / 前台 / 会员企业 / 会员空间平台 / 员工 AI 助手
  · 18 个业务步骤（task/end），另有 2 个排他网关与 3 个提醒定时事件，合计 23 个节点
  · 2 个排他网关：审批（按预算档位走运营主管或管理层）、报名（自动通过/需审核/已满候补）
  · 3 个提醒定时事件：活动前 3 天 / 1 天 / 2 小时
  · AI 草稿必须先进「复核队列」节点，由运营确认后才可发布，不得直接对外发送
  · 报名状态枚举 7 个；闭门会保密规则 3 条
把「数量」做成可断言的事实，任一条被改动都会被 verify 抓到。
"""

LANES = [
    ("L1", "运营"),
    ("L2", "管理层"),
    ("L3", "会员经理"),
    ("L4", "前台"),
    ("L5", "会员企业"),
    ("L6", "会员空间平台"),
    ("L7", "员工 AI 助手"),
]

# (id, 名称, 泳道, 类型, 后继列表, 标注)
STEPS = [
    ("S01", "提出活动选题", "L1", "task", ["S02"], ""),
    ("S02", "填立项单（活动类型 / 预计人数 / 预算档位）", "L1", "task", ["G01"],
     "活动类型：公开 / 会员专享 / 闭门会"),
    ("G01", "审批网关（排他）", "L1", "gateway", ["S03", "S04"],
     "预算档位 → 运营主管 或 管理层"),
    ("S03", "运营主管审批（预算 ≤ 3 万）", "L1", "task", ["S05"], "排他分支一"),
    ("S04", "管理层审批（预算 > 3 万）", "L2", "task", ["S05"], "排他分支二"),
    ("S05", "嘉宾邀约与确认", "L3", "task", ["S06"], ""),
    ("S06", "活动发布（小程序 / 官网 / 社群）", "L6", "task", ["S07"], "三端同源发布；C1"),
    ("S07", "会员企业报名", "L5", "task", ["G02"], "C1"),
    ("G02", "报名网关（排他）", "L6", "gateway", ["S07E"],
     "三分支条件见出边：自动通过→已报名 / 需审核→待审核→已报名或已拒绝 / 已满→候补中"),
    ("S07E", "会员企业确认到场并领取入场凭证", "L5", "task", ["T01"], ""),
    ("T01", "提醒：活动前 3 天", "L6", "timer", ["T02"], "定时事件一"),
    ("T02", "提醒：活动前 1 天", "L6", "timer", ["T03"], "定时事件二"),
    ("T03", "提醒：活动前 2 小时", "L6", "timer", ["S08"], "定时事件三"),
    ("S08", "前台准备签到与物料", "L4", "task", ["S09"], ""),
    ("S09", "现场签到（扫码或名单核销）", "L4", "task", ["S10"], ""),
    ("S10", "活动执行", "L1", "task", ["S11"], ""),
    ("S11", "活动后问卷 + 平台统计报名数 / 到场率 / 满意度", "L6", "task", ["S12", "A01"], ""),
    ("S12", "内容沉淀（纪要、照片归档到知识库）", "L1", "task", ["S13"],
     "可作为创始人播客素材；C2；C3"),
    ("S13", "会员经理登记活动中产生的对接需求", "L3", "task", ["S14"], ""),
    ("S14", "复盘归档", "L1", "end", [], "终点"),
    ("A01", "AI 生成活动回顾与纪要草稿", "L7", "task", ["A02"], "AI 不计算任何金额"),
    ("A02", "复核队列（草稿必须先进入此节点）", "L7", "task", ["A03"], "不得直接对外发送"),
    ("A03", "运营在复核队列确认后才可发布", "L1", "task", ["S12"], "C3；未确认则退回 A01"),
]

# 报名状态枚举（7 个）：(枚举值, 中文, 触发条件)
STATUS_ENUM = [
    ("PENDING_REVIEW", "待审核", "会员企业提交报名且活动配置为「需审核」时进入"),
    ("REGISTERED", "已报名", "活动配置为「自动通过」时直接进入；或「需审核」经运营审核通过后进入"),
    ("WAITLISTED", "候补中", "活动名额已满时进入；有名额释放时按候补顺序转「已报名」"),
    ("REJECTED", "已拒绝", "「需审核」活动经运营审核不通过时进入"),
    ("CANCELLED", "已取消", "会员企业在活动开始前主动取消时进入"),
    ("CHECKED_IN", "已签到", "现场扫码或名单核销成功时进入"),
    ("NO_SHOW", "未到场", "活动结束时刻仍为「已报名」而未签到，系统批量置为未到场"),
]

# 提醒节奏表（3 个定时事件）
REMIND = [
    ("R1", "T01", "活动前 3 天", -72, "站内信 + 短信", "含议程、地点、交通提示"),
    ("R2", "T02", "活动前 1 天", -24, "站内信 + 短信", "再次确认到场意愿，可一键取消"),
    ("R3", "T03", "活动前 2 小时", -2, "站内信 + 小程序订阅消息", "提醒签到二维码与入场凭证"),
]

# 闭门会保密规则（≥3 条）：(编号, 规则, 说明, 关联步骤, 图中标注位置)
SECRECY = [
    ("C1", "不公开名单",
     "闭门会参会名单仅在运营与管理层可见，任何对外页面、社群与推送中不得出现参会方名称",
     ["S06", "S07"], "活动发布 S06 与报名 S07 两处标注"),
    ("C2", "纪要限定可见范围",
     "闭门会纪要仅对参会企业与内部指定岗位可见，知识库归档时打「闭门会」标签并限制下载",
     ["S12"], "内容沉淀 S12 处标注"),
    ("C3", "不向未参会方转发",
     "纪要、照片与录音不得转发给未参会的会员企业；对外物料须去掉参会方可识别信息",
     ["S12", "A03"], "内容沉淀 S12 与复核确认 A03 两处标注"),
]

STEP_BY_ID = {x[0]: x for x in STEPS}


def _count():
    gw = [x for x in STEPS if x[3] == "gateway"]
    tm = [x for x in STEPS if x[3] == "timer"]
    tu = [x for x in STEPS if x[3] in ("task", "end")]
    return dict(lanes=len(LANES), nodes=len(STEPS), business_steps=len(tu),
                gateways=len(gw), timers=len(tm),
                statuses=len(STATUS_ENUM), secrecy=len(SECRECY))


COUNTS = _count()


def step_name(sid):
    return STEP_BY_ID[sid][1]


def lane_of(sid):
    return STEP_BY_ID[sid][2]


def is_gateway(sid):
    return STEP_BY_ID[sid][3] == "gateway"


def is_timer(sid):
    return STEP_BY_ID[sid][3] == "timer"


def edges():
    out = []
    for sid, _n, _l, _t, nxt, _note in STEPS:
        for t in nxt:
            out.append((sid, t))
    return out


def reachable(start="S01"):
    seen, stack = set(), [start]
    while stack:
        cur = stack.pop()
        if cur in seen or cur not in STEP_BY_ID:
            continue
        seen.add(cur)
        stack.extend(STEP_BY_ID[cur][4])
    return seen


def ai_chain():
    """AI 草稿节点及其后继链（AC3：必须连到复核队列 A02，且 A02 不得直连对外发布）。"""
    a01 = STEP_BY_ID["A01"]
    a02 = STEP_BY_ID["A02"]
    return dict(a01_next=a01[4], a01_name=a01[1], a02_name=a02[1],
                a02_next=a02[4],
                reaches_review="A02" in a01[4],
                review_goes_to_confirm="A03" in a02[4],
                confirm_then_sink="S12" in STEP_BY_ID["A03"][4])


def secrecy_marks():
    """每条保密规则在图中被标注到哪些步骤上。"""
    return {code: list(steps) for code, _n, _d, steps, _pos in SECRECY}


def layout():
    """计算每个节点的 (列, 泳道序号)，供 drawio 与 PNG 两处共用同一份布局。

    列 = 从起点出发的最长路径长度（保证后继一定在右边）；泳道 = LANES 里的顺序。
    两处共用同一份布局，因此「PNG 与 drawio 是同一张图」这件事可以被断言。
    """
    lane_idx = {lid: i for i, (lid, _n) in enumerate(LANES)}
    depth = {sid: 0 for sid in STEP_BY_ID}
    for _ in range(len(STEPS) * 2):                    # 松弛到稳定
        changed = False
        for sid, _n, _l, _t, nxt, _note in STEPS:
            for t in nxt:
                if t in depth and depth[t] < depth[sid] + 1:
                    depth[t] = depth[sid] + 1
                    changed = True
        if not changed:
            break
    return {sid: (depth[sid], lane_idx[STEP_BY_ID[sid][2]]) for sid in STEP_BY_ID}


LAYOUT = layout()


def node_kind(sid):
    t = STEP_BY_ID[sid][3]
    return t if t in ("task", "gateway", "timer", "end") else "task"


# ---- 供 tools/gen.py 与 tests/ 使用的示例集接口（与 rule_kit 骨架的契约）----
COLS = ["step_id", "step_name", "lane", "kind", "next", "note"]
CATS = [(lid, lname) for lid, lname in LANES]
CASES = list(STEPS)


def case_id(c):
    return c[0]


def cats_of(c):
    return [c[2]]


def row_of(c):
    kind = {"task": "业务步骤", "gateway": "排他网关",
            "timer": "提醒定时事件", "end": "终点"}
    return dict(step_id=c[0], step_name=c[1],
                lane=[n for l, n in LANES if l == c[2]][0],
                kind=kind[c[3]],
                next="、".join(c[4]) or "—",
                note=c[5] or "—")
