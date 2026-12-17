# -*- coding: utf-8 -*-
"""生成《毕业设计说明书》第 1—4 章初稿（按附件3 的排版规范）。"""
import io
import os
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDOC = os.path.join(BASE, "docs", "毕业设计说明书_第1-5章_初稿.docx")
FIGDIR = os.path.join(BASE, "outputs", "figures")
EXPDIR = os.path.join(BASE, "outputs", "experiments", "figures")

SONG, HEI, TNR = "宋体", "黑体", "Times New Roman"


# ---------------- 排版基础 ----------------
def set_font(run, cn=SONG, en=TNR, size=12, bold=False):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    rf.set(qn("w:eastAsia"), cn)
    rf.set(qn("w:ascii"), en)
    rf.set(qn("w:hAnsi"), en)


def add_body(doc, text, indent=True):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.25
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    if indent:
        pf.first_line_indent = Pt(24)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(text)
    set_font(r, size=12)
    return p


def add_h1(doc, num, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(15.6)
    pf.space_after = Pt(15.6)
    pf.line_spacing = 1.25
    pf.keep_with_next = True
    r = p.add_run(f"{num}  {text}")
    set_font(r, cn=HEI, size=15, bold=False)
    return p


def add_h2(doc, num, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(15.6)
    pf.space_after = Pt(15.6)
    pf.line_spacing = 1.25
    pf.keep_with_next = True
    r = p.add_run(f"{num}  {text}")
    set_font(r, cn=HEI, size=14, bold=False)
    return p


def add_h3(doc, num, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.25
    pf.keep_with_next = True
    r = p.add_run(f"{num}  {text}")
    set_font(r, cn=HEI, size=12, bold=True)
    return p


def add_caption(doc, text, before=3, after=3):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.0
    r = p.add_run(text)
    set_font(r, cn=SONG, size=10.5)


def add_formula(doc, text, num):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.25
    r = p.add_run(f"{text}　　({num})")
    set_font(r, en=TNR, size=12)
    return p


def shade(cell, color):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcpr.append(shd)


def add_table(doc, caption, header, rows, widths=None, group_col=None,
              font_size=9.5, first_col_center=True):
    add_caption(doc, caption, before=6, after=3)
    ncol = len(header)
    table = doc.add_table(rows=1, cols=ncol)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    content_w = Cm(21.0 - 3.0 - 2.0)
    table.width = content_w
    if widths:
        total = sum(widths)
        for i, w in enumerate(widths):
            table.columns[i].width = int(content_w * w / total)
    else:
        for i in range(ncol):
            table.columns[i].width = int(content_w / ncol)

    hdr = table.rows[0]
    trpr = hdr._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)
    for i, h in enumerate(header):
        c = hdr.cells[i]
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        r = p.add_run(h)
        set_font(r, cn=SONG, size=font_size, bold=True)
        shade(c, "F2F2F2")

    for row in rows:
        if group_col is not None and len(row) == 1:
            cells = table.add_row().cells
            merged = cells[0]
            for c in cells[1:]:
                merged = merged.merge(c)
            merged.text = ""
            p = merged.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(row[0])
            set_font(r, cn=HEI, size=font_size, bold=True)
            shade(merged, "EAF1F7")
            continue
        cells = table.add_row().cells
        for i, val in enumerate(row):
            c = cells[i]
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            if i == 0 and first_col_center:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(val))
            set_font(r, cn=SONG, size=font_size)
    # 表后空行
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = 1.0
    return table


def add_figure(doc, path, caption, width_cm=14.0):
    if not os.path.exists(path):
        print("missing figure:", path)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Cm(width_cm))
    add_caption(doc, caption, before=0, after=8)


# ---------------- 内容 ----------------
FEATURE_ROWS = [
    ("TCP 连接基本特征",),
    ("1", "duration", "连接持续时间（秒）", "连续"),
    ("2", "protocol_type", "协议类型（tcp/udp/icmp）", "离散"),
    ("3", "service", "目标主机服务类型（70 种）", "离散"),
    ("4", "flag", "连接正常或错误状态（11 种）", "离散"),
    ("5", "src_bytes", "源到目的方向传输字节数", "连续"),
    ("6", "dst_bytes", "目的到源方向传输字节数", "连续"),
    ("7", "land", "源与目的地址、端口是否相同", "离散"),
    ("8", "wrong_fragment", "错误分片数量", "连续"),
    ("9", "urgent", "urgent 标志数据包数量", "连续"),
    ("TCP 连接内容特征",),
    ("10", "hot", "hot 指示器数量", "连续"),
    ("11", "num_failed_logins", "失败登录次数", "连续"),
    ("12", "logged_in", "是否成功登录", "离散"),
    ("13", "num_compromised", "compromised 条件出现次数", "连续"),
    ("14", "root_shell", "是否获得 root shell", "离散"),
    ("15", "su_attempted", "是否尝试 su root", "离散"),
    ("16", "num_root", "root 访问次数", "连续"),
    ("17", "num_file_creations", "创建文件操作次数", "连续"),
    ("18", "num_shells", "shell 打开次数", "连续"),
    ("19", "num_access_files", "访问控制文件操作次数", "连续"),
    ("20", "num_outbound_cmds", "出站连接命令数（恒为 0）", "连续"),
    ("21", "is_host_login", "是否主机登录", "离散"),
    ("22", "is_guest_login", "是否 guest 登录", "离散"),
    ("基于时间的流量统计特征",),
    ("23", "count", "过去 2 秒内与当前连接同目的主机的连接数", "连续"),
    ("24", "srv_count", "过去 2 秒内与当前连接同服务的连接数", "连续"),
    ("25", "serror_rate", "出现 SYN 错误的连接比例", "连续"),
    ("26", "srv_serror_rate", "同服务出现 SYN 错误的连接比例", "连续"),
    ("27", "rerror_rate", "出现 REJ 错误的连接比例", "连续"),
    ("28", "srv_rerror_rate", "同服务出现 REJ 错误的连接比例", "连续"),
    ("29", "same_srv_rate", "同服务连接比例", "连续"),
    ("30", "diff_srv_rate", "不同服务连接比例", "连续"),
    ("31", "srv_diff_host_rate", "同服务不同主机连接比例", "连续"),
    ("基于主机的流量统计特征",),
    ("32", "dst_host_count", "同目的主机的连接数", "连续"),
    ("33", "dst_host_srv_count", "同目的主机同服务的连接数", "连续"),
    ("34", "dst_host_same_srv_rate", "同目的主机同服务连接比例", "连续"),
    ("35", "dst_host_diff_srv_rate", "同目的主机不同服务连接比例", "连续"),
    ("36", "dst_host_same_src_port_rate", "同目的主机同源端口连接比例", "连续"),
    ("37", "dst_host_srv_diff_host_rate", "同目的主机同服务不同主机连接比例", "连续"),
    ("38", "dst_host_serror_rate", "同目的主机 SYN 错误比例", "连续"),
    ("39", "dst_host_srv_serror_rate", "同目的主机同服务 SYN 错误比例", "连续"),
    ("40", "dst_host_rerror_rate", "同目的主机 REJ 错误比例", "连续"),
    ("41", "dst_host_srv_rerror_rate", "同目的主机同服务 REJ 错误比例", "连续"),
]

ATTACK_ROWS = [
    ("DoS", "back、land、neptune、pod、smurf、teardrop",
     "apache2、mailbomb、processtable、udpstorm、worm"),
    ("Probe", "ipsweep、nmap、portsweep、satan", "mscan、saint"),
    ("R2L", "ftp_write、guess_passwd、imap、multihop、phf、spy、warezclient、warezmaster",
     "httptunnel、named、sendmail、snmpgetattack、snmpguess、xlock、xsnoop"),
    ("U2R", "buffer_overflow、loadmodule、perl、rootkit", "ps、sqlattack、xterm"),
]


def add_chapter4(doc):
    """第 4 章：检测模型设计与性能分析（数据从 results.json / feature_count.csv 读取）。"""
    import json

    import pandas as pd

    exp_dir = os.path.join(BASE, "outputs", "experiments")
    with open(os.path.join(exp_dir, "results.json"), encoding="utf-8") as f:
        res = json.load(f)
    fc = pd.read_csv(os.path.join(exp_dir, "feature_count.csv"), encoding="utf-8-sig")

    binary, multi, imb = res["binary"], res["multi"], res["imbalance"]
    # 注意：全量模型与 2 万条子集模型同名，必须按 n_train 区分，避免后写入的子集记录覆盖全量结果
    b = {r["model"]: r for r in binary if r["n_train"] > 20000}
    m = {r["model"]: r for r in multi if r["n_train"] > 20000}
    im = {v["model"]: v for v in imb}
    expfig = os.path.join(exp_dir, "figures")

    def f4(x):
        return f"{x:.4f}"

    def rows_of(records):
        return [[r["model"], f"{r['n_train']:,}", f4(r["accuracy"]), f4(r["precision_macro"]),
                 f4(r["recall_macro"]), f4(r["f1_macro"]), f4(r["f1_weighted"]),
                 f"{r['fit_seconds']:.1f}", f"{r['latency_ms_per_sample']:.3f}"]
                for r in records]

    def per_rows(rec):
        return [[c, f"{rec['per_class'][c]['support']:,}",
                 f4(rec["per_class"][c]["precision"]),
                 f4(rec["per_class"][c]["recall"]),
                 f4(rec["per_class"][c]["f1"])]
                for c in ["Normal", "DoS", "Probe", "R2L", "U2R"]]

    gb = b["梯度提升树"]
    gb5 = m["梯度提升树"]
    mlp5 = m["多层感知机"]
    rf5 = m["随机森林"]
    nb5 = m["朴素贝叶斯"]
    lr5 = m["逻辑回归"]
    dt5 = m["决策树"]

    add_h1(doc, 4, "检测模型设计与性能分析")
    add_body(doc, "第 3 章确定了官方划分下的评测流程与预处理方案。本章在此基础上，围绕二分类"
                  "（Normal / Anomaly）与五分类（Normal、DoS、Probe、R2L、U2R）两个任务，对多类"
                  "机器学习模型进行对比实验，并通过类别不平衡处理对照、特征重要性分析与特征数量实验，"
                  "分析影响检测性能的关键因素，最终确定系统的部署模型。本章全部结果由实验脚本自动"
                  "计算并保存，可复现。")

    # 4.1
    add_h2(doc, "4.1", "实验环境与评测协议")
    add_h3(doc, "4.1.1", "实验环境")
    add_body(doc, "实验在单机 CPU 环境下完成，未使用 GPU，软硬件配置如表 4-1 所示。")
    add_table(doc, "表 4-1  实验环境与主要工具",
              ["项目", "配置"],
              [["操作系统", "Windows 11 专业工作站版（64 位）"],
               ["处理器", "AMD Ryzen 5 5600，6 核 12 线程"],
               ["内存", "16 GB"],
               ["编程语言", "Python 3.12"],
               ["主要库", "scikit-learn 1.9.1、pandas 3.0.1、numpy 2.3.5、"
                           "imbalanced-learn 0.14.2、matplotlib 3.11.2"],
               ["服务框架", "FastAPI 0.168、uvicorn 0.56（第 6 章系统测试使用）"]],
              widths=[2.6, 8.6])

    add_h3(doc, "4.1.2", "评测协议")
    add_body(doc, "本设计的评测遵循以下协议：（1）严格采用官方 KDDTrain+ 训练、KDDTest+ 测试的划分，"
                  "不进行随机重划分，以保证结果与已有文献可比；（2）独热编码、标准化与重采样均封装在 "
                  "Pipeline 中，且只在训练数据上拟合，测试集不参与任何参数估计；（3）超参数在训练集内部"
                  "通过分层验证确定，测试集仅用于最终评估；（4）二分类与五分类分别实验，报告准确率、"
                  "宏平均精确率、宏平均召回率、宏平均 F1、加权 F1、拟合耗时与单样本推理延迟；"
                  "（5）K 近邻与 RBF 核支持向量机在预测时需对全部训练样本计算距离或核函数，计算开销过大，"
                  "因此在分层抽样的 2 万条子集上训练，并在表中标注训练样本数，其余模型均使用全量训练集；"
                  "（6）除特别说明外，随机种子固定为 42；4.5 节的特征数量实验为降低早停随机性的影响，"
                  "采用 3 个随机种子（42、43、44）的均值±标准差。")

    # 4.2
    add_h2(doc, "4.2", "模型对比实验")
    add_h3(doc, "4.2.1", "二分类实验结果")
    add_body(doc, "二分类结果如表 4-2 与图 4-1 所示。在官方划分下，各模型准确率位于 0.75～0.81 区间。"
                  f"其中梯度提升树表现最好，准确率 {f4(gb['accuracy'])}、宏平均 F1 {f4(gb['f1_macro'])}；"
                  "多层感知机（0.7875）与极端随机树（0.7867）次之；决策树 0.7820；在 2 万条子集上训练的"
                  "K 近邻与 RBF 支持向量机分别为 0.7781 与 0.7706；随机森林 0.7703，低于单棵决策树；"
                  "逻辑回归 0.7536；朴素贝叶斯最低（0.5664）。")
    add_table(doc, "表 4-2  二分类检测结果（KDDTest+）",
              ["模型", "训练样本", "准确率", "宏精确率", "宏召回率", "宏F1", "加权F1",
               "拟合耗时(s)", "延迟(ms)"],
              rows_of(binary),
              widths=[1.7, 1.4, 1.1, 1.2, 1.2, 1.1, 1.1, 1.1, 1.0], font_size=8.5)
    add_figure(doc, os.path.join(expfig, "fig4-1_二分类模型对比.png"),
               "图 4-1  二分类各模型准确率与宏平均 F1", width_cm=15.0)
    add_body(doc, "这一结果与文献中动辄 99% 的报告值存在明显差距，原因在于评测协议不同：文献中的高指标"
                  "多来自随机重划分或未去重的数据，训练集与测试集同分布且存在重复样本；而 KDDTest+ 包含"
                  "训练集从未出现的攻击类型，且类别比例与训练集不同，更能反映模型的泛化能力。本文结果与"
                  "采用官方划分的同类工作（分层 10 折加 KDDTest+ 协议下约 0.84）处于同一量级。")
    add_body(doc, "随机森林在二分类上不及决策树与极端随机树，可能与其 Bagging 抽样在类别不平衡下偏向多数类"
                  "有关；多层感知机训练时间最长，但准确率与其他集成模型接近；朴素贝叶斯由于特征条件独立"
                  "假设在强相关特征上不成立，性能明显落后。")

    add_h3(doc, "4.2.2", "五分类实验结果")
    add_body(doc, "五分类结果如表 4-3 与图 4-2 所示。除朴素贝叶斯外，各模型准确率约在 0.75～0.78 区间，"
                  "与二分类接近；但宏平均 F1 降至 0.48～0.58（朴素贝叶斯仅 "
                  f"{f4(nb5['f1_macro'])}），说明总体准确率并未真实反映模型对少数类的检测能力。")
    add_table(doc, "表 4-3  五分类检测结果（KDDTest+）",
              ["模型", "训练样本", "准确率", "宏精确率", "宏召回率", "宏F1", "加权F1",
               "拟合耗时(s)", "延迟(ms)"],
              rows_of(multi),
              widths=[1.7, 1.4, 1.1, 1.2, 1.2, 1.1, 1.1, 1.1, 1.0], font_size=8.5)
    add_figure(doc, os.path.join(expfig, "fig4-2_五分类模型对比.png"),
               "图 4-2  五分类各模型准确率与宏平均 F1", width_cm=15.0)
    add_body(doc, "按宏平均 F1 排序，多层感知机最高（"
                  f"{f4(mlp5['f1_macro'])}），梯度提升树（{f4(gb5['f1_macro'])}）与逻辑回归"
                  f"（{f4(lr5['f1_macro'])}）接近，决策树 {f4(dt5['f1_macro'])}，极端随机树 0.5473，"
                  f"随机森林 {f4(rf5['f1_macro'])}；按准确率排序则是梯度提升树最高"
                  f"（{f4(gb5['accuracy'])}）。两种排序的差异再次说明：仅以准确率选型会忽视少数类。")
    add_body(doc, "从训练开销看，梯度提升树拟合仅 "
                  f"{gb5['fit_seconds']:.1f} 秒，单样本延迟 {gb5['latency_ms_per_sample']:.3f} 毫秒；"
                  f"多层感知机拟合约 {mlp5['fit_seconds']:.1f} 秒；极端随机树拟合约 "
                  f"{m['极端随机树']['fit_seconds']:.1f} 秒；K 近邻与支持向量机的单样本延迟分别为 "
                  "0.027 与 0.104 毫秒，明显高于树模型。")

    add_h3(doc, "4.2.3", "逐类性能与误差分析")
    add_body(doc, "表 4-3a 与表 4-3b 分别给出宏平均 F1 最优的多层感知机与实际部署的梯度提升树在各类"
                  "别上的指标。")
    add_table(doc, "表 4-3a  多层感知机五分类逐类指标（宏平均 F1 最优）",
              ["类别", "样本数", "精确率", "召回率", "F1"], per_rows(mlp5),
              widths=[2.0, 1.8, 1.8, 1.8, 1.6])
    add_table(doc, "表 4-3b  梯度提升树五分类逐类指标（部署模型）",
              ["类别", "样本数", "精确率", "召回率", "F1"], per_rows(gb5),
              widths=[2.0, 1.8, 1.8, 1.8, 1.6])
    add_body(doc, f"梯度提升树在 Normal、DoS、Probe 三类上的 F1 分别为 "
                  f"{f4(gb5['per_class']['Normal']['f1'])}、"
                  f"{f4(gb5['per_class']['DoS']['f1'])}、"
                  f"{f4(gb5['per_class']['Probe']['f1'])}，而对 R2L 与 U2R 仅为 "
                  f"{f4(gb5['per_class']['R2L']['f1'])} 与 "
                  f"{f4(gb5['per_class']['U2R']['f1'])}，召回率分别为 "
                  f"{f4(gb5['per_class']['R2L']['recall'])} 与 "
                  f"{f4(gb5['per_class']['U2R']['recall'])}。图 4-3 的混淆矩阵进一步显示：测试集 2 885 条 "
                  "R2L 攻击中有 2 397 条（83.1%）被判为正常流量，67 条 U2R 攻击中有 38 条（56.7%）"
                  "被判为正常；DoS 与 Probe 也分别有 12.8% 与 22.0% 被判为正常。")
    add_figure(doc, os.path.join(expfig, "fig4-3_五分类混淆矩阵.png"),
               "图 4-3  五分类混淆矩阵（梯度提升树）", width_cm=11.5)
    add_body(doc, "造成这一现象的原因主要有三点：一是训练样本稀缺，R2L 与 U2R 分别仅 995 条与 52 条，"
                  "模型难以学到稳定的判别边界；二是分布不一致，测试集中有 17 种训练集未出现的攻击子类型，"
                  "模型只能依靠与已知攻击的相似性外推；三是特征层面，R2L 多表现为正常服务上的异常登录或"
                  "文件操作，其单条连接的基本特征与正常流量高度相似，而反映这些差异的内容特征在全体样本"
                  "中高度稀疏，重要性偏低。")
    add_body(doc, f"此外，朴素贝叶斯的 U2R 召回率虽高达 "
                  f"{f4(nb5['per_class']['U2R']['recall'])}，但其准确率仅 {f4(nb5['accuracy'])}、"
                  f"宏平均 F1 仅 {f4(nb5['f1_macro'])}，这是通过大量误判换取少数类召回的退化行为，"
                  "不能作为优势。可见在入侵检测中，召回率、精确率与宏平均 F1 必须结合评价，单看任一项"
                  "指标都可能得出错误结论。")

    # 4.3
    add_h2(doc, "4.3", "类别不平衡处理对照实验")
    add_body(doc, "为考察不平衡处理的效果，以随机森林为基模型，在五分类任务上比较了原始数据、"
                  "class_weight=balanced、SMOTE 以及 SMOTE 与 class_weight 叠加四种方案，"
                  "结果如表 4-4 与图 4-4 所示。")
    add_table(doc, "表 4-4  不平衡处理方案对比（随机森林，五分类）",
              ["方案", "训练样本", "准确率", "宏F1", "R2L召回", "R2L精确", "U2R召回", "U2R精确"],
              [[v["model"], f"{v['n_train']:,}", f4(v["accuracy"]), f4(v["f1_macro"]),
                f4(v["R2L_recall"]), f4(v["R2L_precision"]),
                f4(v["U2R_recall"]), f4(v["U2R_precision"])] for v in imb],
              widths=[2.4, 1.4, 1.1, 1.1, 1.2, 1.2, 1.2, 1.2], font_size=9)
    add_figure(doc, os.path.join(expfig, "fig4-4_不平衡处理对比.png"),
               "图 4-4  不平衡处理方案对比（随机森林，五分类）", width_cm=13.5)
    base = im["原始数据"]
    cw = im["class_weight=balanced"]
    smote = im["SMOTE"]
    both = im["SMOTE+class_weight"]
    add_body(doc, f"原始数据下，随机森林的 U2R 与 R2L 召回率分别只有 {f4(base['U2R_recall'])} 与 "
                  f"{f4(base['R2L_recall'])}。采用 class_weight=balanced 后，U2R 召回升至 "
                  f"{f4(cw['U2R_recall'])}，但 R2L 召回降至 {f4(cw['R2L_recall'])}，准确率下降约 1.3 个"
                  f"百分点；SMOTE 使宏平均 F1 由 {f4(base['f1_macro'])} 升至 {f4(smote['f1_macro'])}，"
                  f"U2R 召回升至 {f4(smote['U2R_recall'])}，但训练样本增至 {smote['n_train']:,} 条，"
                  f"准确率降至 {f4(smote['accuracy'])}；两者叠加取得最佳宏平均 F1"
                  f"（{f4(both['f1_macro'])}）与最高 U2R 召回（{f4(both['U2R_recall'])}），"
                  f"但 R2L 召回仍只有 {f4(both['R2L_recall'])}。")
    add_body(doc, "这说明重采样与代价敏感学习对稀有类召回有明确提升作用，但难以根治“未知攻击 + "
                  "极少样本”的双重困难。同时可以看到，未做任何重采样的梯度提升树在 U2R 与 R2L 上的召回"
                  f"（{f4(gb5['per_class']['U2R']['recall'])}、{f4(gb5['per_class']['R2L']['recall'])}）"
                  "高于上述所有随机森林方案，表明模型本身的拟合能力与不平衡处理同样重要。")
    add_body(doc, "需要指出，U2R 测试样本仅 67 条，召回率每变化一个样本即对应约 1.5 个百分点，且早停与"
                  "随机种子的影响不可忽视（见 4.5 节），因此对少数类指标的解读应保持谨慎。")

    # 4.4
    add_h2(doc, "4.4", "特征重要性与可解释性分析")
    add_body(doc, "以随机森林在训练集上给出的特征重要性为依据，按原始特征聚合（将独热编码的 84 维"
                  "重要性归并回 protocol_type、service、flag 三个原始特征），重要性排在前的特征如图 4-5 "
                  "所示：flag（0.1187）、src_bytes（0.1050）、service（0.0696）、diff_srv_rate（0.0680）、"
                  "dst_bytes（0.0671）、same_srv_rate（0.0661）、dst_host_serror_rate（0.0539）、"
                  "count（0.0535）、dst_host_same_srv_rate（0.0375）、dst_host_diff_srv_rate（0.0372）。")
    add_figure(doc, os.path.join(expfig, "fig4-5_特征重要性.png"),
               "图 4-5  随机森林特征重要性 Top 20", width_cm=12.5)
    add_body(doc, "可见，连接状态标志与错误率、服务比例等统计特征贡献最大，这与 DoS、Probe 类攻击的"
                  "行为模式一致：SYN 泛洪、端口扫描会在 flag、serror_rate、dst_host_serror_rate 等特征上"
                  "留下明显痕迹。字节数与服务类型则提供了业务语义层面的区分信息。")
    add_body(doc, "另一方面，登录、文件操作等内容特征（如 logged_in、num_failed_logins、root_shell）"
                  "未进入前列。这类特征在全体样本中高度稀疏，且其对应的 R2L、U2R 样本数量极少，整体"
                  "重要性被高频的 DoS、Probe 样本稀释。这从特征层面解释了模型对稀有攻击检测能力偏弱"
                  "的原因；若以少数类为目标，可进一步采用按类别的特征重要性分析或 SHAP 方法。")

    # 4.5
    add_h2(doc, "4.5", "特征数量对检测性能的影响")
    add_body(doc, "为考察特征数量对检测性能的影响，按随机森林给出的重要性排序依次取前 k 个原始特征，"
                  "以梯度提升树进行五分类实验，k 取 5、10、15、20、25、30、35、40。为降低早停与随机种子"
                  "带来的波动，每个 k 使用 3 个随机种子（42、43、44）分别训练并取均值与标准差，结果如"
                  "表 4-5 与图 4-6 所示。其中 k=40 时，种子 42 的结果与表 4-3 中梯度提升树完全一致"
                  f"（准确率 {f4(gb5['accuracy'])}、宏平均 F1 {f4(gb5['f1_macro'])}），验证了两组实验"
                  "配置的一致性。")
    add_table(doc, "表 4-5  不同特征数量下的五分类性能（梯度提升树，3 个随机种子均值±标准差）",
              ["特征数 k", "编码维度", "准确率", "宏平均 F1", "U2R 召回", "R2L 召回"],
              [[str(int(r.k)), str(int(r.encoded_dim)),
                f"{r.accuracy:.4f}±{r.accuracy_std:.4f}",
                f"{r.f1_macro:.4f}±{r.f1_macro_std:.4f}",
                f"{r.u2r_recall:.4f}±{r.u2r_recall_std:.4f}",
                f"{r.r2l_recall:.4f}±{r.r2l_recall_std:.4f}"] for r in fc.itertuples()],
              widths=[1.4, 1.4, 2.2, 2.2, 2.2, 2.2], font_size=9)
    add_figure(doc, os.path.join(expfig, "fig4-6_特征数-性能.png"),
               "图 4-6  特征数量对五分类检测性能的影响", width_cm=15.0)
    add_body(doc, "从结果看：第一，准确率对特征数量不敏感，k=5 时已达 "
                  f"{f4(float(fc.iloc[0]['accuracy']))}，k≥30 后稳定在 0.78 左右，仅用少量特征即可"
                  "维持总体准确率；第二，宏平均 F1 总体呈上升趋势，由 k=5 的 "
                  f"{f4(float(fc.iloc[0]['f1_macro']))} 升至 k=35 的 "
                  f"{f4(float(fc[fc.k == 35].iloc[0]['f1_macro']))}，R2L 召回由 "
                  f"{f4(float(fc.iloc[0]['r2l_recall']))} 升至 "
                  f"{f4(float(fc.iloc[-1]['r2l_recall']))}；第三，U2R 召回在 k≥35 时明显提高，但标准差"
                  f"达 {float(fc.iloc[-1]['u2r_recall_std']):.3f}，波动较大，与测试集仅 67 个 U2R 样本"
                  "有关；第四，k=35 与 k=40 的宏平均 F1 分别为 "
                  f"{f4(float(fc[fc.k == 35].iloc[0]['f1_macro']))} 与 "
                  f"{f4(float(fc.iloc[-1]['f1_macro']))}，差异处于标准差范围内，但 k=40 的 R2L 召回"
                  "最高。")
    add_body(doc, "这一结果表明，“少量特征即可保持性能”的结论只在以准确率为目标时成立；若以宏平均 F1 "
                  "与少数类召回为准，过度压缩特征会损失稀有类的检出能力。综合考虑，系统部署仍采用全部"
                  " 40 维特征。")

    # 4.6
    add_h2(doc, "4.6", "模型选型与讨论")
    add_body(doc, "综合准确率、宏平均 F1、稀有类召回、训练开销与可解释性，本文选择梯度提升树作为系统"
                  "部署模型，理由如下：（1）五分类准确率最高（"
                  f"{f4(gb5['accuracy'])}）；（2）宏平均 F1 为 {f4(gb5['f1_macro'])}，与最优的"
                  f"多层感知机（{f4(mlp5['f1_macro'])}）接近；（3）U2R 召回率为 "
                  f"{f4(gb5['per_class']['U2R']['recall'])}，为整体可用模型中最高，且无需构造合成样本；"
                  f"（4）拟合仅 {gb5['fit_seconds']:.1f} 秒、单样本推理延迟 "
                  f"{gb5['latency_ms_per_sample']:.3f} 毫秒，满足在线检测需求；（5）随机森林的特征重要性"
                  "结果可用于解释，弥补梯度提升树不直接输出特征重要性的不足。")
    add_body(doc, "值得注意的是，梯度提升树在不做任何重采样的情况下取得的少数类召回优于随机森林结合 "
                  "SMOTE 的方案，这提示在实际应用中，模型选择与不平衡处理应作为一个整体来考虑，而不是"
                  "默认对数据进行重采样。")
    add_body(doc, "本章工作也存在以下局限：其一，除特征数量实验外，其余结果均基于单一随机种子（42），"
                  "稀有类指标对随机种子较敏感，后续可采用多次重复实验给出置信区间；其二，超参数采用默认"
                  "配置与早停策略，未进行系统的网格或贝叶斯搜索，模型性能仍有提升空间；其三，特征重要性"
                  "基于全体样本计算，对稀有类的解释能力有限，可进一步采用按类别的 SHAP 分析；其四，"
                  "尚未考虑对抗扰动对检测结果的影响；其五，NSL-KDD 数据年代较早，模型在真实网络流量上"
                  "的泛化能力仍需进一步验证。")

    # 4.7
    add_h2(doc, "4.7", "本章小结")
    add_body(doc, "本章在官方划分下开展了系统的模型对比实验。二分类中梯度提升树表现最好"
                  f"（准确率 {f4(gb['accuracy'])}），五分类中多层感知机宏平均 F1 最高"
                  f"（{f4(mlp5['f1_macro'])}）、梯度提升树准确率最高（{f4(gb5['accuracy'])}）。"
                  "逐类分析表明，检测瓶颈集中在 R2L 与 U2R 两类稀有攻击上；不平衡处理对照显示 SMOTE 与 "
                  "class_weight 能提升少数类召回，但代价是精确率与准确率下降；特征重要性分析指出状态标志"
                  "与统计特征占主导，内容特征被少数类样本稀释；特征数量实验表明以准确率为目标时少量特征"
                  "即可，以宏平均 F1 为目标时需保留更多特征。综合各项指标，最终选定梯度提升树作为系统部署"
                  f"模型，其准确率 {f4(gb5['accuracy'])}、宏平均 F1 {f4(gb5['f1_macro'])}、U2R 召回率 "
                  f"{f4(gb5['per_class']['U2R']['recall'])}，训练与推理开销均满足在线检测要求。"
                  "第 5 章将围绕该模型完成检测系统的设计与实现。")


def add_chapter5(doc):
    """第 5 章：检测系统设计与实现。"""
    add_h1(doc, 5, "检测系统设计与实现")
    add_body(doc, "第 4 章通过对比实验确定了系统的部署模型（梯度提升树，五分类）。本章按照软件工程"
                  "流程，从需求分析出发，完成系统总体架构、功能模块、数据库、模型服务与接口以及前端界面"
                  "的设计与实现。系统采用前后端分离架构，后端基于 Python 与 FastAPI 提供 RESTful 接口，"
                  "前端为单页应用，数据存储使用 SQLite，已在本机完成联调并可演示。")

    # ---------------- 5.1 需求分析 ----------------
    add_h2(doc, "5.1", "需求分析")
    add_h3(doc, "5.1.1", "功能需求")
    add_body(doc, "本系统面向网络安全运维人员，围绕“单条检测、批量检测、结果管理、模型管理”四类"
                  "核心任务展开。系统的功能需求如表 5-1 所示。")
    add_table(doc, "表 5-1  系统功能需求",
              ["编号", "功能", "说明"],
              [["F1", "测试集样本载入", "从 KDDTest+ 中按类别随机抽取样本，展示 40 维特征与真实标签，便于演示与核对"],
               ["F2", "单条流量检测", "提交一条 40 维特征，返回五分类判定结果、置信度与各类概率分布"],
               ["F3", "批量 CSV 检测", "上传 CSV 文件批量检测，输出各类数量汇总与逐条预测结果"],
               ["F4", "CSV 解析与预览", "解析上传文件，校验 40 维特征列是否齐全，预览前 5 行数据"],
               ["F5", "检测记录查询", "按时间倒序展示检测记录，包括时间、来源、判定类别、置信度与模型"],
               ["F6", "统计看板", "展示累计检测数、检出攻击数、攻击类型分布与当前模型准确率"],
               ["F7", "模型列表与指标", "列出可用模型、模型文件、五分类准确率与宏平均 F1，标识当前模型"],
               ["F8", "模型切换", "切换当前激活的模型并持久化，后续检测使用所选模型"]],
              widths=[1.0, 2.6, 8.0])
    add_body(doc, "系统涉及两类参与者：检测分析人员负责载入样本、执行单条与批量检测、查看检测记录与"
                  "统计看板；系统管理员在检测分析人员功能的基础上，负责查看模型列表并在候选模型之间切换。")

    add_h3(doc, "5.1.2", "非功能需求")
    add_body(doc, "（1）性能需求。模型单样本推理延迟已在第 4 章测得为 0.003 毫秒，系统层面的设计目标为："
                  "单条检测请求在 200 毫秒内返回，200 条样本的批量检测在 3 秒内完成。")
    add_body(doc, "（2）易用性需求。界面采用三页签布局，操作步骤清晰；攻击类别使用统一的颜色标识；"
                  "载入样本后显示真实标签，便于核对模型判断；输入校验不通过时给出明确的中文提示。")
    add_body(doc, "（3）可部署性需求。系统应能在单机环境下运行，不依赖外部数据库与前端构建工具，"
                  "仅需安装 Python 依赖并通过一条命令启动服务。")
    add_body(doc, "（4）可维护性需求。前后端通过 RESTful 接口解耦，模型以文件形式独立存放，"
                  "模型切换与扩充无需修改业务代码；模型元数据与检测记录分离存储，便于审计与追溯。")
    add_body(doc, "（5）健壮性需求。对缺少特征列、CSV 解析失败、未知模型、模型文件缺失等异常情况"
                  "给出统一的错误响应，避免服务异常退出。")
    add_body(doc, "（6）安全性说明。本系统面向实验室与受控内网环境的演示与评测，暂未实现用户登录与"
                  "权限控制，服务默认仅监听 127.0.0.1；如需对外提供服务，应增加身份认证、HTTPS 与"
                  "访问控制，这一点将在第 6 章与第 5.6 节中作为不足说明。")

    add_h3(doc, "5.1.3", "用例分析")
    add_body(doc, "系统的用例图如图 5-2 所示。检测分析人员与“载入测试集样本”“单条流量检测”"
                  "“批量 CSV 检测”“CSV 解析与预览”“查看检测记录”“查看统计看板”六个用例交互；"
                  "系统管理员与“查看模型列表”“切换当前模型”两个用例交互。批量检测是系统中流程最完整、"
                  "异常分支最多的用例，其用例描述如表 5-2 所示。")
    add_figure(doc, os.path.join(FIGDIR, "fig5-2_系统用例图.png"),
               "图 5-2  系统用例图", width_cm=14.0)
    add_table(doc, "表 5-2  “批量检测”用例描述",
              ["项目", "内容"],
              [["用例名称", "批量检测"],
               ["参与者", "检测分析人员"],
               ["前置条件", "服务已启动且模型可用；已选择包含 40 维特征列的 CSV 文件"],
               ["主事件流", "①用户选择 CSV 文件并点击“解析并预览”，系统返回行列数与前 5 行预览，"
                            "并校验特征列是否齐全；②预览通过后用户点击“开始批量检测”，前端以 multipart "
                            "表单上传文件；③后端逐行调用预测服务并写入检测记录，同时汇总各类别数量；"
                            "④前端展示类别分布与逐条检测结果。"],
               ["异常事件流", "①文件缺少特征列时，预览接口返回缺失列名，前端禁用检测按钮；"
                            "②文件无法解析时返回 400 错误并提示原因；③模型文件不存在时返回 503。"],
               ["后置条件", "本次批量检测结果写入 detections 表，来源标记为 batch，并记录所用模型名称。"]],
              widths=[2.2, 9.4])

    # ---------------- 5.2 总体设计 ----------------
    add_h2(doc, "5.2", "系统总体设计")
    add_h3(doc, "5.2.1", "系统总体架构")
    add_body(doc, "系统采用分层架构，自上而下分为展示层、接口层、业务层与数据层四层，如图 5-1 所示。")
    add_figure(doc, os.path.join(FIGDIR, "fig5-1_系统总体架构.png"),
               "图 5-1  系统总体架构", width_cm=15.0)
    add_body(doc, "展示层由检测页、数据导入页与模型管理页三个页面组成，运行在浏览器中，仅通过 HTTP "
                  "接口与后端交互。接口层由 FastAPI 提供 9 个 RESTful 接口，负责路由分发、参数校验与"
                  "统一错误响应。业务层包含样本载入、预测服务、模型加载与切换、CSV 解析与校验以及"
                  "记录与统计五个功能单元，承载系统的主要业务逻辑。数据层保存模型文件（joblib）、"
                  "模型元数据与激活配置（JSON）、检测记录数据库（SQLite）以及 KDDTest+ 样本库，"
                  "不直接向前端暴露。")
    add_body(doc, "分层的意义在于职责分离：展示层只负责交互与呈现，接口层只做协议转换与校验，"
                  "业务层封装规则，数据层封装存储细节。模型切换、指标查看等操作均在业务层与数据层"
                  "完成，前端无需感知模型文件格式与存储位置。")

    add_h3(doc, "5.2.2", "功能模块划分")
    add_body(doc, "根据功能需求，系统划分为六个模块，各模块的职责与对应接口如表 5-3 所示。")
    add_table(doc, "表 5-3  系统模块划分与职责",
              ["模块", "主要内容", "主要接口"],
              [["前端展示模块", "检测页、数据导入页、模型管理页及其交互逻辑", "调用后端 REST 接口"],
               ["接口层", "路由分发、请求参数校验、错误响应", "/api/*"],
               ["预测服务模块", "组装 40 维特征、调用模型、生成类别与五类概率分布", "/api/detect、/api/detect/csv"],
               ["模型管理模块", "加载模型文件、读取指标、切换并持久化当前模型", "/api/models、/api/models/active"],
               ["数据访问模块", "检测记录写入、查询与统计汇总", "/api/records、/api/stats"],
               ["样例数据模块", "读取 KDDTest+ 并按类别随机抽样", "/api/sample"]],
              widths=[2.3, 5.6, 3.7], font_size=9.5)

    add_h3(doc, "5.2.3", "检测业务流程")
    add_body(doc, "单条检测与批量检测共享同一预测服务，其交互流程如图 5-3 所示。以单条检测为例：用户在前端"
                  "载入样本并点击检测后，前端向 /api/detect 提交 40 维特征；接口层完成参数解析后调用"
                  "预测服务，预测服务读取当前激活的模型，经 Pipeline 内的预处理与分类器计算得到类别"
                  "及五类概率；随后接口层把检测记录写入 SQLite（包含所用模型名称），最后将结果以 JSON "
                  "返回前端，前端渲染判定结果、概率分布并刷新记录与看板。批量检测的流程与之相同，"
                  "只是逐行执行并额外返回类别汇总。")
    add_figure(doc, os.path.join(FIGDIR, "fig5-3_检测业务流程时序图.png"),
               "图 5-3  检测业务流程时序图", width_cm=15.0)

    add_h3(doc, "5.2.4", "运行环境与部署方式")
    add_body(doc, "系统的运行环境与第 4 章实验环境一致（见表 4-1），服务端仅依赖 Python 标准库及 "
                  "FastAPI、uvicorn、scikit-learn、pandas、numpy、joblib 等第三方库，前端为单个 HTML "
                  "文件，无需 Node.js 构建。在项目根目录执行以下命令即可启动服务：")
    add_body(doc, "python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8010",
             indent=False)
    add_body(doc, "启动后在浏览器访问 http://127.0.0.1:8010 即可使用系统。项目主要目录包括："
                  "app/backend 存放后端服务代码，app/frontend 存放前端页面，outputs/experiments "
                  "存放模型文件、指标数据与实验图表，outputs/detections.db 为检测记录数据库，"
                  "scripts 存放数据预处理、模型训练、实验与文档生成脚本。")

    # ---------------- 5.3 数据库设计 ----------------
    add_h2(doc, "5.3", "数据库设计")
    add_h3(doc, "5.3.1", "概念设计")
    add_body(doc, "系统涉及两个核心实体：模型与检测记录。一个模型可以产生多条检测记录，二者为 1∶N "
                  "的联系；检测记录通过 model 字段记录产生该记录的模型名称。数据库的 E-R 图如图 5-4 "
                  "所示。模型实体以“文件 + 元数据”的形式保存，不作为数据库表，因此图中将其作为逻辑"
                  "实体列出。")
    add_figure(doc, os.path.join(FIGDIR, "fig5-4_数据库ER图.png"),
               "图 5-4  检测系统 E-R 图", width_cm=15.0)

    add_h3(doc, "5.3.2", "逻辑结构设计")
    add_body(doc, "系统只需一张检测记录表 detections，其结构如表 5-4 所示。检测时间、来源、类别、"
                  "置信度、是否攻击、真实标签与模型名称是查询与统计所必需的字段；detail 字段预留用于"
                  "保存概率分布等扩展信息。")
    add_table(doc, "表 5-4  detections 表结构",
              ["字段名", "类型", "说明", "约束/备注"],
              [["id", "INTEGER", "主键，自增", "PRIMARY KEY"],
               ["created_at", "TEXT", "检测时间，格式为 YYYY-MM-DD HH:MM:SS", "NOT NULL"],
               ["source", "TEXT", "来源：manual 为单条检测，batch 为批量检测", "—"],
               ["category", "TEXT", "判定类别（Normal/DoS/Probe/R2L/U2R）", "—"],
               ["confidence", "REAL", "最大预测概率", "—"],
               ["is_attack", "INTEGER", "是否攻击：0 为正常，1 为攻击", "—"],
               ["true_label", "TEXT", "样本真实标签（可空）", "—"],
               ["model", "TEXT", "产生该记录的模型名称", "旧库自动补列"],
               ["detail", "TEXT", "扩展信息（JSON）", "预留"]],
              widths=[1.9, 1.5, 5.4, 2.4], font_size=9)

    add_h3(doc, "5.3.3", "数据组织与兼容设计")
    add_body(doc, "系统的数据分为三类：模型资产（outputs/experiments 下的 model_final.joblib、"
                  "model_rf_multi.joblib 及其元数据 JSON）、运行配置（active_model.json，记录当前"
                  "激活模型）和检测记录（outputs/detections.db）。服务启动时自动调用 init_db 建表；"
                  "为兼容早期版本创建的数据库，init_db 会检查 detections 表是否包含 model 列，若缺失则"
                  "执行 ALTER TABLE 自动补充，避免旧数据无法读取。检测记录按 id 倒序返回，并支持按"
                  "小时统计趋势，供看板展示。")

    # ---------------- 5.4 模型服务与接口 ----------------
    add_h2(doc, "5.4", "模型服务与接口设计")
    add_h3(doc, "5.4.1", "模型加载与切换")
    add_body(doc, "系统维护一个模型注册表，将模型标识映射到模型文件与说明：gbdt 对应模型文件 "
                  "model_final.joblib，rf 对应 model_rf_multi.joblib。服务首次预测时按 active_model.json "
                  "中的标识加载对应模型并缓存；当管理员通过 /api/models/active 请求切换模型时，"
                  "后端先尝试加载目标模型，确认文件存在且可正常反序列化后才写入配置文件并替换缓存，"
                  "保证切换失败不会破坏当前可用状态。模型卡片上展示的准确率与宏平均 F1 来自模型元数据"
                  "与第 4 章实验结果，与论文中的数值保持一致。")
    add_body(doc, "模型文件保存的是包含预处理与分类器的完整 Pipeline，因此切换模型时不需要单独处理"
                  "特征编码与标准化。这一设计使模型切换只需一个标识，降低了运维成本。")

    add_h3(doc, "5.4.2", "预处理与在线推理的一致性")
    add_body(doc, "离线训练时，特征编码、标准化与分类器被封装在同一 Pipeline 中；保存模型时整个 "
                  "Pipeline 一并持久化。在线推理时，系统把输入的 40 维特征按与训练时相同的顺序组织为"
                  "数据框，直接调用 Pipeline 的 predict_proba 方法，预处理参数（编码字典与标准化均值、"
                  "方差）随模型一起加载，从而保证在线与离线使用完全相同的数据变换。")
    add_body(doc, "对于类别型特征，独热编码器设置了 handle_unknown=ignore，在线输入中出现训练集未见"
                  "过的取值时会被编码为全零向量而不会抛出异常。推理前系统会检查 40 个特征是否齐全，"
                  "缺少任意一列即返回 400 错误并提示缺失列名，避免因输入不完整导致错误预测。")

    add_h3(doc, "5.4.3", "接口设计")
    add_body(doc, "后端共提供 9 个 RESTful 接口，覆盖样本载入、单条检测、批量检测、文件预览、"
                  "模型管理、记录查询与统计等全部功能，接口清单如表 5-5 所示。")
    add_table(doc, "表 5-5  系统接口清单",
              ["方法", "路径", "请求参数/请求体", "说明"],
              [["GET", "/api/meta", "无", "返回当前模型、类别、特征与指标"],
               ["GET", "/api/sample", "category（可选）", "随机返回一条测试集样本及其真实标签"],
               ["POST", "/api/detect", "JSON：features 键值对", "单条检测，返回判定与概率分布"],
               ["POST", "/api/detect/csv", "form-data：file", "批量检测，返回汇总与逐条结果"],
               ["POST", "/api/csv/preview", "form-data：file", "解析预览、行列数与特征列校验"],
               ["GET", "/api/models", "无", "模型列表、指标与当前激活模型"],
               ["POST", "/api/models/active", "JSON：id", "切换当前模型"],
               ["GET", "/api/records", "limit（可选）", "按时间倒序返回检测记录"],
               ["GET", "/api/stats", "无", "累计检测数、攻击分布与时间趋势"],
               ["GET", "/", "无", "系统前端页面"]],
              widths=[1.1, 3.4, 3.0, 4.4], font_size=9)
    add_body(doc, "单条检测接口的返回字段如表 5-6 所示。其中 category 为五个类别之一的英文名，"
                  "category_zh 为对应的中文名称，confidence 为最大预测概率，distribution 给出五类的"
                  "完整概率分布，is_attack 用于前端按正常或攻击进行颜色区分。样本接口额外返回 "
                  "true_label 与 true_category，用于演示时核对检测结果。")
    add_table(doc, "表 5-6  检测相关接口返回字段",
              ["字段", "类型", "说明"],
              [["category", "string", "判定类别（Normal/DoS/Probe/R2L/U2R）"],
               ["category_zh", "string", "判定类别的中文名称"],
               ["confidence", "number", "最大预测概率，取值 0～1"],
               ["distribution", "object", "五类概率分布，键为类别名"],
               ["is_attack", "boolean", "是否判定为攻击"],
               ["true_label", "string", "真实标签（样本接口必返，检测接口可选返回）"],
               ["true_category", "string", "真实标签对应的五大类（样本接口返回）"],
               ["features", "object", "40 维特征（样本接口返回）"],
               ["summary / results", "object / array", "批量接口的类别计数与逐条结果"]],
              widths=[2.6, 1.8, 7.4], font_size=9)

    add_h3(doc, "5.4.4", "异常处理与输入校验")
    add_body(doc, "接口层对常见异常情况进行了统一处理：缺少特征列时返回 400 并给出前若干个缺失列名；"
                  "CSV 无法解析时返回 400；切换未知模型时返回 404；模型文件不存在时返回 503 或 400；"
                  "模型加载失败时返回 500。所有错误均以 FastAPI 的标准格式返回 detail 字段，前端通过"
                  "弹窗提示具体原因。")
    add_body(doc, "在实现过程中还解决了两个工程细节问题：其一，pandas 与 numpy 的标量类型无法直接"
                  "被 JSON 序列化，接口返回前通过类型转换函数统一转为原生 Python 类型，避免 500 错误；"
                  "其二，测试集原始文件为 43 列（41 维特征、标签与难度等级），读取时严格按 43 个列名"
                  "解析，防止因列错位导致特征与标签错配。")

    # ---------------- 5.5 前端界面 ----------------
    add_h2(doc, "5.5", "前端界面设计与实现")
    add_h3(doc, "5.5.1", "页面结构")
    add_body(doc, "前端为单页应用，顶部为系统标题与所属单位，其下为“检测”“数据导入”“模型管理”"
                  "三个页签，页面顶部固定显示三个指标卡：累计检测数、检出攻击数与当前模型准确率。"
                  "页面通过 URL 哈希（#detect、#import、#models）记录当前页签，刷新后可直接定位到"
                  "对应页面。")

    add_h3(doc, "5.5.2", "检测页")
    add_body(doc, "检测页是系统的主界面，如图 5-5 所示。左侧上方为单条流量检测卡片：用户可在下拉框中"
                  "选择样本类别（任意、正常、异常或四类具体攻击），点击“载入测试集样本”后显示 40 维特征"
                  "与真实标签；点击“开始检测”后，下方结果区显示判定类别、置信度、真实标签以及五类概率"
                  "分布条。左侧下方展示最近检测记录，包括时间、来源、判定、置信度与所用模型；右侧为"
                  "攻击类型分布（全部记录）与记录列表。")
    add_figure(doc, os.path.join(FIGDIR, "fig5-5_检测页.png"),
               "图 5-5  检测页界面", width_cm=15.0)

    add_h3(doc, "5.5.3", "数据导入页")
    add_body(doc, "数据导入页如图 5-6 所示，提供 CSV 文件的解析预览与批量检测功能。点击“解析并预览”"
                  "后，页面显示文件的行列数、是否包含标签列、特征列校验结果以及前 5 行数据；仅当 40 维"
                  "特征齐全时，“开始批量检测”按钮才被启用。检测完成后，页面展示各类别数量、分布条与"
                  "前 100 条检测结果表格。")
    add_figure(doc, os.path.join(FIGDIR, "fig5-6_数据导入页.png"),
               "图 5-6  数据导入页界面", width_cm=15.0)

    add_h3(doc, "5.5.4", "模型管理页")
    add_body(doc, "模型管理页如图 5-7 所示，展示模型列表与指标。当前激活的模型以高亮卡片显示并带有"
                  "“当前模型”标识，其他可用模型提供“设为当前模型”按钮。页面同时显示各模型的说明、"
                  "模型文件名、五分类准确率与宏平均 F1，方便使用者在指标与模型之间建立对应关系。")
    add_figure(doc, os.path.join(FIGDIR, "fig5-7_模型管理页.png"),
               "图 5-7  模型管理页界面", width_cm=15.0)

    add_h3(doc, "5.5.5", "前端实现要点")
    add_body(doc, "前端由单个 HTML 文件构成，样式使用内联 CSS，交互逻辑使用原生 JavaScript，未引入"
                  "第三方前端框架与图表库，因而部署简单、离线可用。与后端的数据交互统一通过 fetch "
                  "封装函数完成，并对非 2xx 响应解析 detail 字段后提示用户。页签切换、记录刷新与统计"
                  "更新均采用局部 DOM 渲染，不依赖页面重载；类别颜色在 CSS 中统一定义，检测结果、"
                  "分布条与记录表使用同一套配色，便于快速识别。")
    add_body(doc, "为避免重复加载，模型列表仅在进入模型管理页时请求；每次检测或批量检测完成后，前端"
                  "自动刷新统计与最近记录，使看板数据与数据库保持一致。")

    # ---------------- 5.6 本章小结 ----------------
    add_h2(doc, "5.6", "本章小结")
    add_body(doc, "本章完成了网络异常流量检测系统的设计与实现。在需求分析的基础上，系统采用展示层、"
                  "接口层、业务层与数据层四层架构，划分为六个功能模块，设计了包含 9 个字段的检测记录表"
                  "与 9 个 RESTful 接口，实现了单条检测、批量检测、记录查询、统计看板、模型查看与切换"
                  "等功能，并给出了检测页、数据导入页与模型管理页三个前端界面。系统将预处理与分类器"
                  "封装为同一 Pipeline，保证在线检测与离线实验的一致性；通过模型注册表与激活配置文件"
                  "支持模型切换；通过对旧数据库自动补列、统一错误码与输入校验提升了健壮性。"
                  "第 6 章将对系统进行功能测试、性能测试与一致性验证。")


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.0)
    sec.header_distance = Cm(1.5)
    sec.footer_distance = Cm(0.75)

    normal = doc.styles["Normal"]
    normal.font.name = TNR
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

    # 文档标题（草稿标记）
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("基于NSL-KDD与机器学习的网络异常流量检测系统设计与实现")
    set_font(r, cn=HEI, size=16, bold=True)
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run("毕业设计说明书（初稿·第 1—5 章）")
    set_font(r2, cn=HEI, size=12)
    doc.add_paragraph()

    # ================= 第 1 章 =================
    add_h1(doc, 1, "引言")

    add_h2(doc, "1.1", "课题设计的背景与意义")
    add_body(doc, "随着互联网与信息技术的快速发展，网络已深度融入社会生产与生活的各个方面，"
                  "成为支撑社会运行的重要基础设施。与此同时，网络也成为各类攻击的主要目标。拒绝服务攻击、"
                  "端口扫描与探测、恶意入侵与本地权限提升等行为不仅会造成服务中断、数据泄露与财产损失，"
                  "还可能危及关键信息基础设施的安全稳定运行。如何在复杂多变的网络环境中及时发现异常流量、"
                  "准确识别攻击类型，已成为网络安全领域的重要研究课题。")
    add_body(doc, "防火墙、访问控制与加密技术构成了网络安全的第一道防线，但其主要作用在于阻断与防护，"
                  "难以发现已经绕过边界防护的入侵行为。入侵检测系统（Intrusion Detection System，IDS）"
                  "通过对网络流量或主机行为进行实时监测与分析，识别偏离正常行为模式的流量，是防火墙之后"
                  "不可或缺的第二道防线。传统的入侵检测方法以专家规则与特征匹配为主，面对攻击手段的快速"
                  "演化，存在规则库维护成本高、对未知攻击与变种攻击识别能力弱、误报率偏高等问题。")
    add_body(doc, "机器学习方法能够从历史流量数据中自动学习攻击行为的判别模式，在检测准确率与泛化能力上"
                  "具有明显优势，已成为入侵检测领域的主流技术路线。然而，训练与评测数据的选择直接影响研究"
                  "结论的可信度。KDD Cup 99 数据集虽然被广泛使用，但存在大量冗余记录，会使分类器偏向高频"
                  "样本、削弱对稀有攻击的学习能力。NSL-KDD 在该数据集基础上删除了训练集中的冗余记录并对"
                  "测试集去重，同时按难度等级重新采样，使不同难度样本的分布更加均衡，评测结果具有较好的"
                  "可比性，因而成为入侵检测算法验证的经典基准数据集[1]。")
    add_body(doc, "本课题以 NSL-KDD 为数据基础，系统比较多种机器学习模型的检测性能，针对稀有攻击样本"
                  "极度稀缺的问题研究改进策略，并将最优模型封装为可运行的检测系统。从工程角度看，"
                  "本课题可形成一套从数据处理、模型训练到在线检测与可视化分析的完整链路，为网络安全防护"
                  "提供可落地的工具；从研究角度看，本课题强调规范化评测协议与少数类检测能力，"
                  "对纠正当前研究中普遍存在的指标虚高问题具有一定的参考价值。")

    add_h2(doc, "1.2", "国内外研究现状")
    add_body(doc, "入侵检测的智能化研究已开展多年，按照所用模型的不同，大致可以分为传统机器学习、"
                  "集成学习与深度学习三条技术路线；围绕样本不平衡与评测方法，也形成了相对独立的研究分支。")

    add_h3(doc, "1.2.1", "基于传统机器学习的方法")
    add_body(doc, "早期研究多采用决策树、K 近邻、支持向量机与朴素贝叶斯等经典算法。此类方法模型结构简单、"
                  "训练速度快、结果可解释，在特征区分度较高的攻击类型上表现良好。但其性能高度依赖人工特征"
                  "工程，且对样本分布敏感：当某一类攻击样本极少时，模型往往会牺牲该类别的召回率以换取总体"
                  "准确率。此外，单一模型难以兼顾多类攻击的差异性，容易出现“多数类准确、少数类失效”的现象。")

    add_h3(doc, "1.2.2", "基于集成学习的方法")
    add_body(doc, "集成学习通过组合多个基学习器提升泛化能力，随机森林、梯度提升树、XGBoost 与 LightGBM "
                  "等模型在入侵检测任务上通常表现最好。此类方法对特征尺度不敏感、能够输出特征重要性，"
                  "兼具性能与可解释性。已有研究将 LightGBM 与 SMOTE 上采样结合，在缓解样本不平衡的同时"
                  "提升了检测效率[2]；也有工作将 SMOTE-Tomek Link 综合采样与加权投票集成模型相结合，"
                  "进一步降低了误报与漏报[3]。这些研究说明，集成学习与重采样策略的组合是提升检测性能的"
                  "有效途径。")

    add_h3(doc, "1.2.3", "基于深度学习的方法")
    add_body(doc, "近年来，深度学习被广泛引入入侵检测领域。多层感知机、卷积神经网络、循环神经网络以及"
                  "注意力机制等结构能够自动学习特征之间的非线性关系，在特征表达上具有优势。已有研究提出"
                  "基于多头注意力机制与双向长短时记忆网络（MHA-BiLSTM）的流量异常检测方法，通过注意力"
                  "机制提取不同维度特征之间的关系，并利用 Highway 连接缓解深层网络的梯度消失问题，"
                  "在 NSL-KDD 上验证了有效性[4]。相关研究指出，深度学习在异构流量表征、样本不均衡与"
                  "模型可解释性方面仍面临挑战[5][6]。")
    add_body(doc, "值得注意的是，深度学习模型参数量大、训练成本高，且判定过程难以解释；在 NSL-KDD 这类"
                  "特征维度仅 41 维、样本规模十余万条的数据集上，复杂模型相对集成模型的性能优势并不显著，"
                  "这也提示模型选型应综合考虑性能、成本与可解释性。")

    add_h3(doc, "1.2.4", "类别不平衡与评测方法研究")
    add_body(doc, "样本不平衡是入侵检测的固有难题。合成少数类过采样技术（SMOTE）通过在少数类样本之间"
                  "插值生成新样本，被广泛用于缓解该问题；其变体如 Borderline-SMOTE、SMOTE-Tomek 等"
                  "进一步针对噪声与边界样本做了改进。代价敏感学习则通过为不同类别设置不同误分类代价，"
                  "使模型在训练中更关注少数类。此外，两阶段检测（先区分正常与异常，再细分攻击类型）"
                  "也是常见的工程化思路。")
    add_body(doc, "在评测方法上，McHugh 对 1998 与 1999 年 DARPA 评测的有效性提出了系统性质疑[7]，"
                  "指出数据构造方式与评测协议会显著影响结论。近年来的实证研究进一步表明，采用随机重划分、"
                  "或在划分前完成标准化与过采样，会造成信息泄露，使检测指标明显虚高[8]。因此，"
                  "严格保持官方训练/测试划分、将预处理限制在训练数据内部完成，是保证结论可信的前提。")

    add_h3(doc, "1.2.5", "现有研究的不足")
    add_body(doc, "综合上述分析，现有研究主要存在以下四方面不足：")
    add_body(doc, "（1）评测协议不统一。大量文献报告 99% 以上的准确率，但多采用随机划分或未去重的数据，"
                  "与官方 KDDTest+ 上的结果不可比，难以横向对照。")
    add_body(doc, "（2）少数类检测被系统性忽视。训练集中 U2R 仅 52 条，多数模型对该类的召回率接近于零，"
                  "却因总体准确率较高而被视为有效，存在明显的评价偏差。")
    add_body(doc, "（3）重模型、轻系统。深度学习类研究多止步于离线指标，缺少从数据输入到告警呈现的"
                  "完整系统实现，难以直接用于实际运维。")
    add_body(doc, "（4）可解释性不足。安全运维人员需要了解模型判定为攻击的依据，仅输出类别与概率"
                  "难以支撑处置决策。")
    add_body(doc, "针对上述不足，本课题以规范化评测为前提，以少数类检测能力为重点，以可运行的检测系统"
                  "为载体，并辅以特征重要性分析，力求在工程实现与结论可信度上形成互补。")

    add_h2(doc, "1.3", "主要设计内容与预期成果")
    add_body(doc, "本课题围绕“数据预处理—模型对比—系统实现—测试验证”的主线展开，主要内容包括：")
    add_body(doc, "（1）数据集分析与预处理。统计 NSL-KDD 训练集与测试集的样本规模与五类分布，"
                  "分析 41 维特征的物理含义，完成攻击子类型映射、常数列剔除、类别特征独热编码与"
                  "数值特征标准化，并设计面向稀有攻击的类别不平衡处理方案。")
    add_body(doc, "（2）检测模型设计与对比实验。选取决策树、K 近邻、支持向量机、朴素贝叶斯、随机森林、"
                  "梯度提升树与多层感知机等模型，在严格保持官方划分的前提下开展二分类与五分类对比实验，"
                  "完成超参数调优、不平衡处理对照与特征重要性分析，确定系统部署模型。")
    add_body(doc, "（3）检测系统设计与实现。采用前后端分离架构，实现单样本检测、批量检测、检测记录管理与"
                  "结果可视化等功能，并以统一的数据接口保证在线检测与离线实验的一致性。")
    add_body(doc, "（4）系统测试与结果分析。完成功能测试与性能测试，统计准确率、宏平均 F1、单样本推理"
                  "延迟等指标，并与离线实验结果交叉验证。")
    add_body(doc, "本文已完成数据预处理与模型对比实验。实验结果表明，在官方 KDDTest+ 上，"
                  "二分类准确率处于 0.75～0.81 区间，其中梯度提升树最高（0.8092）；五分类准确率最高约 0.78，"
                  "但宏平均 F1 仅为 0.33～0.58，性能损失主要来自 R2L 与 U2R 两类稀有攻击。"
                  "上述结果既验证了规范化评测的必要性，也为后续章节的改进与系统实现提供了依据。")
    add_body(doc, "全文共六章。第 1 章介绍课题背景、研究现状与主要设计内容；第 2 章阐述入侵检测的基本理论、"
                  "机器学习算法与系统技术方案；第 3 章分析 NSL-KDD 数据集并给出预处理方案；"
                  "第 4 章开展模型对比与性能分析；第 5 章完成检测系统的设计与实现；"
                  "第 6 章给出系统测试结果与全文总结。")

    # ================= 第 2 章 =================
    add_h1(doc, 2, "主要理论与技术方案选择")

    add_h2(doc, "2.1", "入侵检测系统概述")
    add_h3(doc, "2.1.1", "入侵检测系统的分类")
    add_body(doc, "按照数据来源的不同，入侵检测系统可分为主机型与网络型两类。主机型 IDS 部署在被保护主机上，"
                  "通过分析系统日志、系统调用序列与文件完整性等信息发现异常，能够感知主机层面的细粒度行为，"
                  "但会占用主机资源，且难以发现网络层面的扫描与 flooding 类攻击。网络型 IDS 部署在网络"
                  "关键节点，通过抓取并分析网络数据包识别攻击，覆盖面广、对主机透明，是当前的主流形态。")
    add_body(doc, "按照检测原理的不同，入侵检测系统可分为误用检测与异常检测两类。误用检测基于已知攻击的"
                  "特征或规则进行匹配，检测准确率高、误报少，但无法识别未知攻击，规则库需要持续更新。"
                  "异常检测先建立正常行为的基线模型，将偏离基线的行为判为异常，具备发现未知攻击的能力，"
                  "但误报率相对较高。两类方法各有优劣，实际系统常将二者结合使用。")
    add_body(doc, "本设计面向网络型场景，采用以误用检测为主的监督式分类思路：以标注好的连接记录训练分类器，"
                  "将每条流量判定为正常或具体的攻击类别，并在后续工作中讨论异常检测作为补充的可能性。"
                  "入侵检测系统的基本分类如图 2-1 所示。")
    add_figure(doc, os.path.join(FIGDIR, "fig2-1_入侵检测系统分类.png"),
               "图 2-1  入侵检测系统分类", width_cm=13.5)

    add_h3(doc, "2.1.2", "检测性能评价指标")
    add_body(doc, "对二分类问题，记真正例（攻击被判为攻击）为 TP、假正例（正常被判为攻击）为 FP、"
                  "真负例（正常被判为正常）为 TN、假负例（攻击被判为正常）为 FN，则有：")
    add_formula(doc, "Accuracy = (TP + TN) / (TP + TN + FP + FN)", "2-1")
    add_formula(doc, "Precision = TP / (TP + FP)，Recall = TP / (TP + FN)", "2-2")
    add_formula(doc, "F1 = 2 × Precision × Recall / (Precision + Recall)", "2-3")
    add_body(doc, "在多分类场景下，还需区分宏平均与加权平均。宏平均对每个类别先计算指标再取算术平均，"
                  "各类别权重相同；加权平均则按各类样本数加权。二者的计算公式为：")
    add_formula(doc, "F1_macro = (1/N) × Σ F1_i，F1_weighted = Σ (n_i / n) × F1_i", "2-4")
    add_body(doc, "由于 NSL-KDD 的类别分布极不均衡（U2R 仅占训练集的 0.04%），总体准确率容易被多数类主导。"
                  "若模型将所有样本判为正常，其准确率仍可达 43%，但完全丧失检测能力。因此本设计以宏平均 F1 "
                  "作为主要评价指标，并逐类报告精确率与召回率，以客观反映模型对稀有攻击的检测能力。")

    add_h2(doc, "2.2", "机器学习算法分析与选择")
    add_body(doc, "为全面比较不同建模范式在异常流量检测中的表现，本设计选取六类具有代表性的算法，"
                  "覆盖单模型、集成模型与神经网络三种范式。")

    add_h3(doc, "2.2.1", "决策树")
    add_body(doc, "决策树通过递归划分特征空间构建树形结构，每个内部节点依据某个特征的最优分割点将样本"
                  "分配到子节点，叶节点给出类别判定。划分准则通常采用信息增益、信息增益率或基尼指数。"
                  "决策树的优点是模型直观、可解释性强、训练与预测速度快；缺点是容易过拟合，"
                  "对数据扰动敏感，单棵树对复杂攻击模式的表达能力有限。")

    add_h3(doc, "2.2.2", "集成学习")
    add_body(doc, "随机森林采用 Bagging 思想，从训练集中有放回地抽样生成多个子集，分别训练决策树并"
                  "通过投票决定最终类别。由于样本与特征的随机性，随机森林显著降低了单棵树的方差，"
                  "抗过拟合能力强，且可输出特征重要性，便于分析关键特征。")
    add_body(doc, "梯度提升树采用 Boosting 思想，串行训练一系列弱学习器，每一轮拟合前一轮的残差，"
                  "逐步降低整体损失。相比随机森林，梯度提升树通常具有更高的精度，但训练过程为串行，"
                  "且对超参数较为敏感。本设计采用直方图加速的梯度提升树实现，以降低大规模样本上的"
                  "训练开销。")

    add_h3(doc, "2.2.3", "K 近邻")
    add_body(doc, "K 近邻基于“相似样本具有相似标签”的假设，将待测样本在特征空间中距离最近的 K 个"
                  "训练样本的多数类别作为预测结果。该算法无需显式训练，实现简单，但预测阶段需要计算"
                  "待测样本与全部训练样本的距离，时间和空间开销随训练集规模线性增长，对高维数据尤为明显。")

    add_h3(doc, "2.2.4", "支持向量机")
    add_body(doc, "支持向量机通过寻找最大间隔超平面实现分类，并借助核函数将样本映射到高维空间以处理"
                  "非线性问题。其在中小规模、高维数据上表现稳健，泛化能力强；但训练复杂度随样本数增长"
                  "较快，且对核函数与惩罚参数的选择较为敏感，多分类时需构造多个二分类器。")

    add_h3(doc, "2.2.5", "朴素贝叶斯")
    add_body(doc, "朴素贝叶斯基于贝叶斯定理，并假设各特征在给定类别下条件独立。其计算代价极低、"
                  "适合高维数据，且具有增量学习能力。但在入侵检测场景中，连接特征之间存在明显相关性"
                  "（如 count 与 srv_count、serror_rate 与 srv_serror_rate），条件独立假设难以成立，"
                  "会削弱其判别能力，通常作为基线模型使用。")

    add_h3(doc, "2.2.6", "多层感知机")
    add_body(doc, "多层感知机由输入层、若干隐藏层与输出层构成，通过反向传播与梯度下降优化权重，"
                  "能够拟合特征之间的非线性关系。其优点是结构灵活、表达能力较强；缺点是参数量较大、"
                  "训练耗时较长，且结果缺乏可解释性。本设计将其作为深度学习范式的对照模型。")
    add_body(doc, "上述算法的特点对比如表 2-1 所示。综合考虑检测性能、训练开销与可解释性，本设计将七种"
                  "模型全部纳入对比实验，并以集成学习模型作为系统部署的主要候选。")

    add_table(doc, "表 2-1  各机器学习算法特点对比",
              ["模型", "建模范式", "主要优点", "主要不足"],
              [
                  ["决策树", "单模型", "可解释、训练快", "易过拟合、表达力有限"],
                  ["随机森林", "Bagging 集成", "抗过拟合、可输出特征重要性", "模型体积较大"],
                  ["梯度提升树", "Boosting 集成", "精度高、训练快（直方图实现）", "对超参数较敏感"],
                  ["K 近邻", "实例学习", "无需训练、实现简单", "预测开销大、对高维敏感"],
                  ["支持向量机", "核方法", "中小规模上泛化能力强", "大规模训练慢、多分类需组合"],
                  ["朴素贝叶斯", "概率模型", "计算极快、适合高维", "特征独立假设难成立"],
                  ["多层感知机", "神经网络", "非线性表达能力强", "训练慢、不可解释"],
              ],
              widths=[2.0, 2.2, 4.2, 4.0])

    add_h2(doc, "2.3", "系统技术方案选择")
    add_h3(doc, "2.3.1", "总体技术路线")
    add_body(doc, "本设计的总体技术路线包括数据准备、预处理与特征工程、模型训练与调优、模型评估与选型、"
                  "模型服务封装以及检测系统可视化六个环节，如图 2-2 所示。各环节通过统一的特征定义与"
                  "数据接口衔接，保证离线实验与在线检测的一致性。")
    add_figure(doc, os.path.join(FIGDIR, "fig2-2_总体技术路线.png"),
               "图 2-2  总体技术路线", width_cm=15.0)

    add_h3(doc, "2.3.2", "开发框架与工具选择")
    add_body(doc, "数据处理与模型训练采用 Python 语言，基于 pandas 完成数据读取与统计，numpy 完成数值计算，"
                  "scikit-learn 提供模型、预处理与评价工具，imbalanced-learn 实现 SMOTE 等重采样方法。"
                  "模型与预处理对象使用 joblib 持久化，便于服务端加载。")
    add_body(doc, "服务端采用 FastAPI 框架构建 RESTful 接口，具有类型校验、自动生成接口文档、"
                  "异步处理等特性，适合承载模型推理服务；检测记录使用 SQLite 存储，无需额外部署数据库，"
                  "便于在实验室环境下复现。前端采用单页应用形式，通过原生 JavaScript 调用接口，"
                  "并利用 HTML/CSS 与内联绘图实现攻击类型分布、检测趋势等可视化，避免引入额外构建工具。"
                  "该方案在保证功能完整的前提下显著降低了部署复杂度。")

    add_h3(doc, "2.3.3", "评测协议设计")
    add_body(doc, "为保证实验结论可信，本设计在评测协议上采取三项措施：其一，严格使用官方 KDDTrain+ 与 "
                  "KDDTest+ 划分，不进行随机重划分，使结果与已有文献具有可比性；其二，将独热编码、"
                  "标准化与重采样全部封装在 Pipeline 中，仅在训练数据上拟合，杜绝测试信息泄露；"
                  "其三，以宏平均 F1 与逐类召回率作为主要指标，避免总体准确率掩盖少数类失效问题。"
                  "上述设计与文献[8]的建议一致。")

    # ================= 第 3 章 =================
    add_h1(doc, 3, "NSL-KDD 数据集分析与预处理")

    add_h2(doc, "3.1", "数据集介绍")
    add_h3(doc, "3.1.1", "数据集来源与沿革")
    add_body(doc, "1998 年，美国国防部高级研究计划局（DARPA）在 MIT 林肯实验室开展入侵检测评估，"
                  "采集了包含多种攻击的原始网络流量。1999 年的 KDD Cup 在此基础上构造出 KDD Cup 99 "
                  "数据集，共约 490 万条连接记录、41 维特征，攻击划分为 DoS、Probe、R2L、U2R 四大类，"
                  "长期以来被作为入侵检测研究的标准数据集。")
    add_body(doc, "然而，KDD Cup 99 存在明显缺陷：训练集中攻击记录的冗余率高达约 93%，"
                  "分类器会因此偏向高频记录，难以学习 U2R、R2L 等稀有攻击；测试集中的重复记录同样会"
                  "使评测结果被容易样本抬高。2009 年，Tavallaee 等人提出 NSL-KDD 数据集[1]，"
                  "在删除训练集冗余记录、对测试集去重的基础上，按记录被 21 个学习器正确分类的次数"
                  "（difficulty level，1～21）重新采样，使不同难度的样本分布更加均衡，"
                  "也使不同方法的评测结果更具可比性。")

    add_h3(doc, "3.1.2", "数据文件构成")
    add_body(doc, "NSL-KDD 提供多个版本的数据文件，其构成如表 3-1 所示。本设计使用 KDDTrain+ 作为训练集、"
                  "KDDTest+ 作为测试集，二者共同构成完整的评测协议。")
    add_table(doc, "表 3-1  NSL-KDD 数据文件构成",
              ["文件名", "记录数", "说明"],
              [
                  ["KDDTrain+.txt", "125 973", "完整训练集，含攻击子类型与难度等级"],
                  ["KDDTrain+_20Percent.txt", "25 192", "训练集 20% 子集，适合快速实验"],
                  ["KDDTest+.txt", "22 544", "完整测试集，含训练集未出现的攻击类型"],
                  ["KDDTest-21.txt", "11 850", "去除难度等级 21 样本的子集"],
              ],
              widths=[4.2, 2.0, 6.0])

    add_h2(doc, "3.2", "类别分布与不平衡分析")
    add_body(doc, "对 KDDTrain+ 与 KDDTest+ 的类别分布进行统计，结果分别如表 3-2、表 3-3 所示。"
                  "训练集共 125 973 条，其中正常流量 67 343 条，占 53.46%；DoS 45 927 条，占 36.46%；"
                  "Probe 11 656 条，占 9.25%；R2L 995 条，占 0.79%；U2R 仅 52 条，占 0.041%。")
    add_table(doc, "表 3-2  训练集 KDDTrain+ 类别分布",
              ["类别", "记录数", "占比", "与 Normal 之比"],
              [
                  ["Normal", "67 343", "53.46%", "1 : 1"],
                  ["DoS", "45 927", "36.46%", "1 : 1.47"],
                  ["Probe", "11 656", "9.25%", "1 : 5.78"],
                  ["R2L", "995", "0.79%", "1 : 67.7"],
                  ["U2R", "52", "0.041%", "1 : 1 295"],
                  ["合计", "125 973", "100%", "—"],
              ],
              widths=[2.6, 2.6, 2.4, 3.4])
    add_body(doc, "测试集的分布与训练集存在明显差异：共 22 544 条，其中正常流量 9 711 条（43.08%），"
                  "DoS 7 460 条（33.09%），Probe 2 421 条（10.74%），R2L 2 885 条（12.80%），"
                  "U2R 67 条（0.30%）。R2L 的占比由训练集的 0.79% 上升至 12.80%，"
                  "U2R 的占比亦由 0.041% 上升至 0.30%。")
    add_table(doc, "表 3-3  测试集 KDDTest+ 类别分布",
              ["类别", "记录数", "占比", "与训练集占比对比"],
              [
                  ["Normal", "9 711", "43.08%", "下降 10.38 个百分点"],
                  ["DoS", "7 460", "33.09%", "下降 3.37 个百分点"],
                  ["Probe", "2 421", "10.74%", "上升 1.49 个百分点"],
                  ["R2L", "2 885", "12.80%", "上升 12.01 个百分点"],
                  ["U2R", "67", "0.30%", "上升 0.26 个百分点"],
                  ["合计", "22 544", "100%", "—"],
              ],
              widths=[2.4, 2.4, 2.2, 4.4])
    add_body(doc, "从表 3-2 可以看出，训练集的类别分布极不均衡：U2R 与 Normal 之比约为 1 : 1 295，"
                  "R2L 与 Normal 之比约为 1 : 68。这种分布会使分类器在优化总体误差时倾向于多数类，"
                  "导致稀有攻击的召回率极低。因此，仅报告总体准确率无法反映模型的真实检测能力，"
                  "必须结合宏平均 F1 与逐类召回率进行评价，并在建模阶段引入不平衡处理策略。"
                  "两类数据集的类别分布对比如图 3-1 所示。")
    add_figure(doc, os.path.join(EXPDIR, "fig3-1_类别分布.png"),
               "图 3-1  NSL-KDD 训练集与测试集类别分布", width_cm=13.0)

    add_h2(doc, "3.3", "攻击类型映射与未知攻击分析")
    add_body(doc, "NSL-KDD 的原始标签为具体的攻击子类型（如 neptune、satan 等），共 22 种出现在训练集中。"
                  "为便于多分类建模，需将其归并为 DoS、Probe、R2L、U2R 四大类，映射关系如表 3-4 所示。")
    add_table(doc, "表 3-4  攻击子类型与五大类映射关系",
              ["大类", "训练集出现的子类型", "仅在测试集出现的子类型"],
              [[a, b, c] for a, b, c in ATTACK_ROWS],
              widths=[1.4, 6.0, 6.0])
    add_body(doc, "值得注意的是，测试集中有 17 种攻击子类型在训练集中从未出现，包括 apache2、mailbomb、"
                  "mscan、saint、httptunnel、snmpgetattack、snmpguess、xlock、xsnoop、named、sendmail、"
                  "ps、sqlattack、xterm、processtable、udpstorm 与 worm。这些“未知攻击”只能依赖与已知"
                  "攻击的相似性进行推断，是 R2L 与 U2R 两类召回率偏低的重要原因之一。这一现象也说明，"
                  "NSL-KDD 的测试集并非训练集分布的简单延续，能够在一定程度上检验模型的泛化能力。")

    add_h2(doc, "3.4", "特征体系分析")
    add_body(doc, "NSL-KDD 的每条记录包含 41 维特征，按语义可分为四组：TCP 连接基本特征（第 1～9 维）、"
                  "TCP 连接内容特征（第 10～22 维）、基于时间的流量统计特征（第 23～31 维）以及"
                  "基于主机的流量统计特征（第 32～41 维）。前两组描述单条连接的固有属性，"
                  "后两组通过统计窗口刻画连接的上下文环境，是识别 DoS、Probe 类攻击的关键。"
                  "全部特征的说明如表 3-5 所示。")
    add_table(doc, "表 3-5  NSL-KDD 的 41 维特征说明",
              ["编号", "特征名称", "含义", "类型"],
              FEATURE_ROWS,
              widths=[1.2, 5.0, 6.4, 1.4],
              group_col=0, font_size=9)
    add_body(doc, "对特征取值进行统计分析可以发现两类问题。其一是常数列：num_outbound_cmds 在全部样本中"
                  "恒为 0，不携带任何判别信息，应在建模时剔除。其二是近似常量列：land、urgent、"
                  "wrong_fragment 等特征绝大多数取值为 0，仅在极少数攻击样本中出现非零值，"
                  "这类特征虽然区分度较高，但覆盖样本过少，容易导致模型过拟合。本设计保留这些特征"
                  "参与建模，并在特征重要性分析中观察其实际贡献。")

    add_h2(doc, "3.5", "数据预处理")
    add_h3(doc, "3.5.1", "预处理流程")
    add_body(doc, "数据预处理的目标是将原始文本记录转换为适合机器学习模型处理的数值矩阵，同时避免"
                  "测试信息泄露。整体流程如图 3-2 所示，依次完成攻击类型映射、常数列剔除、"
                  "类别特征独热编码、数值特征标准化以及训练集内部的 SMOTE 重采样。")
    add_figure(doc, os.path.join(FIGDIR, "fig3-1_数据预处理流程.png"),
               "图 3-2  数据预处理流程", width_cm=15.0)

    add_h3(doc, "3.5.2", "类别特征编码")
    add_body(doc, "表中 protocol_type、service 与 flag 三个特征为字符串类型，需转换为数值形式。"
                  "若直接采用标签编码，会人为引入大小关系，误导模型对特征相似性的判断。因此本设计"
                  "采用独热编码：protocol_type 展开为 3 维（tcp、udp、icmp），service 展开为 70 维，"
                  "flag 展开为 11 维，合计 84 维。编码后需保证测试集中的未知取值不会导致错误，"
                  "因此设置 handle_unknown 参数为 ignore，将未出现过的取值编码为全零向量。")

    add_h3(doc, "3.5.3", "数值特征标准化")
    add_body(doc, "数值特征之间的量纲差异极大：src_bytes、dst_bytes 可达 10^8 量级，而各类 rate 特征"
                  "取值位于 [0, 1] 区间；count、srv_count 等计数特征的取值范围又与前两者不同。"
                  "若直接输入距离敏感类模型（如 K 近邻、支持向量机、多层感知机），大数值特征会主导"
                  "距离计算。为此本设计采用 Z-score 标准化，将每个特征变换为均值为 0、标准差为 1 的分布：")
    add_formula(doc, "x' = (x − μ) / σ", "3-1")
    add_body(doc, "其中 μ 与 σ 分别为该特征在训练集上的均值与标准差。需要强调的是，标准化参数只能由"
                  "训练集估计，再应用于测试集，否则会造成测试信息泄露。")

    add_h3(doc, "3.5.4", "特征维度变化与防泄露设计")
    add_body(doc, "经过上述处理后，特征维度由原始的 41 维变为 121 维，具体变化如表 3-6 所示。")
    add_table(doc, "表 3-6  预处理前后特征维度变化",
              ["处理阶段", "维度", "说明"],
              [
                  ["原始特征", "41", "含 3 个字符串特征与 1 个常数列"],
                  ["剔除常数列", "40", "num_outbound_cmds 恒为 0"],
                  ["独热编码后", "121", "37 个数值特征 + 84 个编码特征"],
              ],
              widths=[3.4, 1.8, 7.0])
    add_body(doc, "为防止信息泄露，本设计将编码、标准化与重采样统一封装在 Pipeline 中："
                  "Pipeline 在训练数据上 fit 时记录编码字典与标准化参数，在测试数据上仅执行 transform。"
                  "这一设计保证测试集的信息不会参与任何参数估计，也使离线实验与在线检测共享同一套"
                  "预处理逻辑，从工程上避免了“训练—推理不一致”的问题。")

    add_h2(doc, "3.6", "类别不平衡处理")
    add_h3(doc, "3.6.1", "SMOTE 算法原理")
    add_body(doc, "SMOTE 通过在少数类样本之间进行线性插值来合成新样本，从而缓解类别不平衡。"
                  "对少数类中的每个样本 x_i，从其 K 个最近邻中随机选取一个样本 x_ni，"
                  "在两者连线上随机取一点作为新样本：")
    add_formula(doc, "x_new = x_i + λ × (x_ni − x_i)，λ ∈ [0, 1]", "3-2")
    add_body(doc, "与简单复制样本的随机过采样相比，SMOTE 合成的样本位于少数类的特征空间内部，"
                  "能够在一定程度上扩展少数类的决策区域，降低过拟合风险。但当少数类样本极少或分布分散时，"
                  "插值可能生成位于类别边界甚至多数类区域的“噪声样本”，反而损害精确率。")

    add_h3(doc, "3.6.2", "本文的重采样策略")
    add_body(doc, "考虑到 U2R 仅 52 条样本，若将全部类别补齐至多数类数量，将生成约 33 万个样本，"
                  "既增加训练开销，也容易引入大量合成噪声。因此本设计采用分档目标策略：保持 Normal 与 "
                  "DoS 不变，将 Probe 补充至 20 000 条、R2L 补充至 15 000 条、U2R 补充至 8 000 条，"
                  "重采样后样本总数为 156 270 条，具体如表 3-7 所示。")
    add_table(doc, "表 3-7  SMOTE 重采样前后样本数量",
              ["类别", "重采样前", "重采样后", "扩充倍数"],
              [
                  ["Normal", "67 343", "67 343", "1.00"],
                  ["DoS", "45 927", "45 927", "1.00"],
                  ["Probe", "11 656", "20 000", "1.72"],
                  ["R2L", "995", "15 000", "15.08"],
                  ["U2R", "52", "8 000", "153.85"],
                  ["合计", "125 973", "156 270", "1.24"],
              ],
              widths=[2.6, 2.8, 2.8, 2.8])
    add_body(doc, "需要强调的是，SMOTE 仅在训练集上执行，测试集保持原始分布不变，否则将失去评测意义。"
                  "此外，U2R 的扩充倍数高达 153 倍，合成的样本与原始样本存在较大差异，"
                  "其效果需通过对照实验客观评估。")

    add_h3(doc, "3.6.3", "代价敏感学习")
    add_body(doc, "除重采样外，代价敏感学习是另一种应对不平衡的思路。其核心是在损失函数中为不同类别"
                  "赋予不同的误分类代价，使少数类的错误被放大。在 scikit-learn 中可通过 class_weight "
                  "参数实现，取值为 balanced 时，各类权重与其样本数成反比。相比 SMOTE，代价敏感学习"
                  "不改变样本分布、不增加训练开销，但可能使模型过度偏向少数类而抬高误报率。"
                  "本设计将两种策略及其组合均纳入对照实验，以数据为依据进行选择。")

    add_h2(doc, "3.7", "训练集与测试集差异分析")
    add_h3(doc, "3.7.1", "类别比例差异")
    add_body(doc, "如 3.2 节所述，测试集中 R2L 的占比由训练集的 0.79% 上升至 12.80%，U2R 由 0.041% "
                  "上升至 0.30%，而 Normal 与 DoS 的占比相应下降。这种分布偏移意味着，即便模型在训练集上"
                  "取得很高的准确率，在测试集上也未必能够保持；同时也说明 NSL-KDD 的测试集对少数类"
                  "给予了更高的考查权重。")

    add_h3(doc, "3.7.2", "未知攻击类型")
    add_body(doc, "3.3 节已指出，测试集包含 17 种训练集未出现的攻击子类型。以 R2L 为例，测试集共 2 885 条，"
                  "其中相当一部分属于 httptunnel、snmpgetattack、snmpguess 等未知类型；"
                  "U2R 的 67 条中也包含 ps、sqlattack、xterm 等未知类型。模型对这些样本只能依据"
                  "与已知攻击的特征相似性进行推断，因而召回率普遍偏低。")

    add_h3(doc, "3.7.3", "对评测的影响")
    add_body(doc, "上述两项差异共同决定了：在官方划分下，模型的绝对指标会明显低于随机划分情形。"
                  "因此本设计在后续实验中统一采用官方划分，并在报告中同时给出准确率、宏平均 F1 与"
                  "逐类召回率，以完整反映模型的真实能力，避免片面追求总体准确率。")

    add_h2(doc, "3.8", "本章小结")
    add_body(doc, "本章介绍了 NSL-KDD 数据集的来源、文件构成与特征体系，统计了训练集与测试集的类别分布，"
                  "完成了攻击子类型到五大类的映射，并分析了训练集与测试集在类别比例和攻击类型上的差异。"
                  "在此基础上，给出了包含攻击映射、常数列剔除、独热编码、标准化与 SMOTE 重采样的"
                  "预处理流程，并通过 Pipeline 封装从工程上杜绝了信息泄露。"
                  "本章的分析为第 4 章的模型对比实验提供了数据基础与评测前提。")

    add_chapter4(doc)

    add_chapter5(doc)

    # 参考文献（初稿）
    add_h1(doc, "参 考 文 献", "").runs[0].text = "参考文献"
    refs = [
        "[1] Tavallaee M, Bagheri E, Lu W, et al. A detailed analysis of the KDD CUP 99 data set[C]"
        "//Proceedings of the 2009 IEEE Symposium on Computational Intelligence for Security and "
        "Defense Applications. Ottawa, 2009: 1-6.",
        "[2] 石瑶, 黄春光, 程海. 基于LightGBM算法的高效入侵检测系统[J]. 计算机应用与软件, "
        "2025, 42(11): 383-389.",
        "[3] 李润杰, 张小庆, 刘昌华. 融合SMOTE-Tomek Link与集成模型的入侵检测方法[J]. "
        "计算机技术与发展, 2024, 34(7): 100-107.",
        "[4] 叶文冰, 詹仕华. 基于MHA-BiLSTM的网络流量异常检测方法[J]. 现代信息科技, 2024, 8(2): 65-69.",
        "[5] 孙剑文, 张斌, 常禾雨. 网络异常检测中的流量表示研究[J]. 通信学报, 2025, 46(1): 192-209.",
        "[6] 徐精诚, 陈学斌, 董燕灵. 基于深度森林的多类型DDoS攻击检测方法[J]. 软件导刊, "
        "2024, 23(2): 106-112.",
        "[7] McHugh J. Testing intrusion detection systems: a critique of the 1998 and 1999 DARPA "
        "intrusion detection system evaluations as performed by Lincoln Laboratory[J]. ACM "
        "Transactions on Information and System Security, 2000, 3(4): 262-294.",
        "[8] 贾栋豪. 基于机器学习的网络入侵检测系统研究[D]. 唐山: 华北理工大学, 2023.",
        "[9] 齐国红. 基于深度学习的工业控制网络入侵检测系统设计与实现[D]. 石河子: 石河子大学, 2023.",
        "[10] 吴艳, 章璜. 基于K-SMOTE随机森林算法的物联网网络安全态势评估[J]. 物联网技术, "
        "2025, 15(24): 21-23. DOI:10.16667/j.issn.2095-1302.2025.24.004.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = 1.25
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.left_indent = Pt(24)
        pf.first_line_indent = Pt(-24)
        r = p.add_run(ref)
        set_font(r, size=10.5)

    doc.save(OUTDOC)
    print("saved:", OUTDOC)

    d = Document(OUTDOC)
    text = "".join(p.text for p in d.paragraphs)
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                text += c.text
    print("总字符数约:", len(text))
    print("表格数:", len(d.tables), "段落数:", len(d.paragraphs))


if __name__ == "__main__":
    build()
