# -*- coding: utf-8 -*-
"""生成 draw.io（mxGraph）源文件与 PNG。两者共用 engine.LAYOUT 同一份布局。

为什么手写 mxGraph XML 而不引入绘图库：draw.io 的源文件就是纯文本 XML，
买家双击即可在 app.diagrams.net 打开编辑；引库反而要额外的运行时依赖。
"""
import engine as E
from xml.sax.saxutils import escape, quoteattr

LANE_W = 110          # 左侧泳道标题宽
COL_W = 200           # 每列宽
NODE_W = 160          # 节点宽
NODE_H = 70           # 节点高
LANE_H = 120          # 每条泳道高
PAD = 20

STYLE = {
    "task": "rounded=1;whiteSpace=wrap;html=0;fillColor=#E8F3FF;strokeColor=#0052D9;"
            "fontSize=11;align=center;verticalAlign=middle;",
    "gateway": "rhombus;whiteSpace=wrap;html=0;fillColor=#FFF1E9;strokeColor=#ED7B2F;"
               "fontSize=10;align=center;verticalAlign=middle;",
    "timer": "hexagon;whiteSpace=wrap;html=0;fillColor=#E8F7EE;strokeColor=#2E9E5B;"
             "fontSize=10;align=center;verticalAlign=middle;",
    "end": "ellipse;whiteSpace=wrap;html=0;fillColor=#F2F3F5;strokeColor=#333B47;"
           "fontSize=11;align=center;verticalAlign=middle;fontStyle=1;",
    "lane": "swimlane;horizontal=0;startSize=34;whiteSpace=wrap;html=0;fillColor=#FAFBFC;"
            "strokeColor=#C3CAD4;fontSize=12;fontStyle=1;align=center;verticalAlign=middle;",
}
EDGE = ("edgeStyle=orthogonalEdgeStyle;rounded=0;html=0;endArrow=block;endFill=1;"
        "strokeColor=#5A6474;fontSize=9;labelBackgroundColor=#FFFFFF;")


def _pos(sid):
    col, row = E.LAYOUT[sid]
    return (LANE_W + PAD + col * COL_W,
            row * LANE_H + (LANE_H - NODE_H) / 2 + 10)


def _label(sid):
    """节点文字：名称 + 保密/提醒标注（换行用 &#10;）。"""
    name = E.step_name(sid)
    marks = []
    for code, cname, _d, steps, _p in E.SECRECY:
        if sid in steps:
            marks.append("[%s %s]" % (code, cname))
    return "\n".join([name] + marks) if marks else name


def build_xml():
    width = LANE_W + PAD * 2 + (max(c for c, _r in E.LAYOUT.values()) + 1) * COL_W
    height = len(E.LANES) * LANE_H + PAD * 2
    out = ['<mxfile host="app.diagrams.net" type="device">',
           '  <diagram id="activity-bp" name="活动全流程泳道图">',
           '    <mxGraphModel dx="1600" dy="900" grid="1" gridSize="10" guides="1" '
           'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
           'pageWidth="%d" pageHeight="%d" math="0" shadow="0">' % (width, height),
           '      <root>',
           '        <mxCell id="0" />',
           '        <mxCell id="1" parent="0" />']
    for i, (lid, lname) in enumerate(E.LANES):
        out.append('        <mxCell id="lane_%s" value=%s style=%s vertex="1" parent="1">'
                   % (lid, quoteattr(lname), quoteattr(STYLE["lane"])))
        out.append('          <mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry" />'
                   % (PAD, PAD + i * LANE_H, width - PAD * 2, LANE_H))
        out.append('        </mxCell>')
    for sid in E.STEP_BY_ID:
        col, row = E.LAYOUT[sid]
        lane = E.LANES[row][0]
        x = 40 + col * COL_W
        y = 12 + (LANE_H - NODE_H) / 2
        kind = E.node_kind(sid)
        out.append('        <mxCell id="%s" value=%s style=%s vertex="1" parent="lane_%s">'
                   % (sid, quoteattr(_label(sid)), quoteattr(STYLE[kind]), lane))
        out.append('          <mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry" />'
                   % (x, y, NODE_W, NODE_H))
        out.append('        </mxCell>')
    for k, (a, b) in enumerate(E.edges(), 1):
        lbl = ""
        if E.is_gateway(a):
            idx = E.STEP_BY_ID[a][4].index(b)
            note = E.STEP_BY_ID[a][5]
            branches = ["自动通过", "需审核", "已满进候补"] if a == "G02" else ["分支一", "分支二"]
            lbl = branches[idx] if idx < len(branches) else ""
        out.append('        <mxCell id="e%d" value=%s style=%s edge="1" parent="1" '
                   'source="%s" target="%s">' % (k, quoteattr(lbl), quoteattr(EDGE), a, b))
        out.append('          <mxGeometry relative="1" as="geometry" />')
        out.append('        </mxCell>')
    out += ['      </root>', '    </mxGraphModel>', '  </diagram>', '</mxfile>']
    return "\n".join(out) + "\n"
