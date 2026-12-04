# 活动全流程泳道图：立项审批、报名签到到复盘沉淀（全部虚构）

本包为「活动全流程泳道图」交付物：draw.io 源文件（可直接在 app.diagrams.net 打开编辑）+ 全宽泳道图 PNG + 4 张分段放大图 + 含各表与图的 PDF + 5 sheet 的 Excel（步骤说明表 / 报名状态枚举表 / 提醒节奏表 / 闭门会保密规则 / 节点清单）+ 步骤说明 Markdown。全部内容为**虚构**，不含真实个人信息或企业信息。

## 一条命令复跑

```
python tools/gen.py             # 重新生成 docs/ 下全部交付物
python tools/verify.py          # 逐条断言 AC（19 条），任何一条失败即非零退出
python -m pytest tests -q       # 用例逐条比对 CSV 期望值
python tools/mutate.py          # 变异测试：改坏引擎 12 处，每处都必须让 verify 变红
python tools/build_docs.py      # 由实跑结果重生成 README / DATA_PROVENANCE / ACCEPTANCE
python tools/make_zip.py        # 打包 + SHA256SUMS
```

## 目录

| 路径 | 内容 |
| --- | --- |
| `pkg/engine.py` | 业务规则引擎 + 示例定义 + 情形编号 |
| `pkg/render.py` | 逐例 Markdown 渲染 |
| `docs/activity_flow.drawio` | draw.io 源文件（mxGraph XML，可直接在 app.diagrams.net 打开编辑） |
| `docs/activity_flow.png` | 全宽泳道图 PNG（7 泳道 / 23 节点 / 24 条边） |
| `docs/shots/` | 4 张分段放大图（列 0~6 / 6~12 / 12~18 / 18~21），便于看清单个节点文字 |
| `docs/activity_flow.pdf` | 含泳道图与全部表格的 PDF（内嵌中文字体子集） |
| `docs/activity_flow.xlsx` | 5 sheet：步骤说明表 / 报名状态枚举表 / 提醒节奏表 / 闭门会保密规则 / 节点清单 |
| `docs/activity_flow.md` | 步骤说明 Markdown（规模、Mermaid 总览、步骤总表、逐节点说明） |
| `docs/steps.csv` | 节点与边的主数据（18 行 6 列） |
| `tools/verify.py` | AC 断言器（17 条） |
| `tools/mutate.py` | 变异测试（12 处，每处先重跑 gen 再断言） |
| `tools/verify.py` | AC 断言器（19 条，非零退出可接 CI） |
| `tools/mutate.py` | 变异测试（12 处） |
| `tools/pii_scan.py` | PII 扫描（手机 / 邮箱 / 身份证 / 银行卡） |
| `report/` | 本次双平台实跑日志（打包时快照，不参与校验和） |

## 口径说明

- 7 条岗位泳道：运营 / 管理层 / 会员经理 / 前台 / 会员企业 / 会员空间平台 / 员工 AI 助手
- 18 个业务步骤，另有 2 个排他网关与 3 个提醒定时事件，合计 23 个节点
- 审批网关按预算档位排他分流：≤3 万走运营主管，>3 万走管理层
- 报名网关排他三分支：自动通过 → 已报名；需审核 → 待审核 → 已报名或已拒绝；已满 → 候补中
- 三个提醒定时事件：活动前 3 天 / 1 天 / 2 小时
- 报名状态枚举 7 个，每个状态写明进入条件
- AI 助手仅生成草稿，草稿必须进复核队列由运营确认后才可发布，不得直接对外发送；AI 不计算任何金额
- 闭门会保密规则 3 条：不公开名单 / 纪要限定可见范围 / 不向未参会方转发，并在图中对应步骤标注
