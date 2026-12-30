"""生成轨道 B（附加②③）的实验报告 DOCX。"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
FIGS = ROOT / 'docs' / 'figs'
OUT = ROOT / 'docs' / '轨道B_压缩与剪裁实验报告.docx'

DARK = RGBColor(0x1F, 0x3A, 0x5F)
GRAY = RGBColor(0x59, 0x59, 0x59)


# ---------------------------------------------------------------- 基础样式
def set_run(run, ascii_font='Times New Roman', east='宋体', size=10.5,
            bold=False, color=None, italic=False):
    run.font.name = ascii_font
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), east)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def setup(doc):
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin = section.bottom_margin = Cm(2.3)
    section.left_margin = section.right_margin = Cm(2.4)

    normal = doc.styles['Normal']
    normal.font.name = 'Times New Roman'
    normal.font.size = Pt(10.5)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), '宋体')
    normal.paragraph_format.line_spacing = 1.3
    normal.paragraph_format.space_after = Pt(3)

    for name, size in (('Heading 1', 15), ('Heading 2', 12.5), ('Heading 3', 11)):
        style = doc.styles[name]
        style.font.name = 'Times New Roman'
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = DARK
        style.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), '黑体')
        style.paragraph_format.space_before = Pt(10)
        style.paragraph_format.space_after = Pt(4)


def para(doc, text='', first_line=True, size=10.5, bold=False, east='宋体',
         align=None, color=None, space_after=3):
    p = doc.add_paragraph()
    if first_line:
        p.paragraph_format.first_line_indent = Pt(21)
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        set_run(p.add_run(text), east=east, size=size, bold=bold, color=color)
    return p


def rich(doc, parts, first_line=True, size=10.5, align=None, space_after=3):
    """parts: [(text, bold)] 或 [(text, bold, east)]"""
    p = doc.add_paragraph()
    if first_line:
        p.paragraph_format.first_line_indent = Pt(21)
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    for item in parts:
        text, bold = item[0], item[1]
        east = item[2] if len(item) > 2 else '宋体'
        set_run(p.add_run(text), east=east, size=size, bold=bold)
    return p


def bullet(doc, text, size=10.5):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.25
    set_run(p.add_run(text), size=size)
    return p


def numbered(doc, text, size=10.5):
    p = doc.add_paragraph(style='List Number')
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.25
    set_run(p.add_run(text), size=size)
    return p


def shade(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tc_pr.append(shd)


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    set_run(p.add_run(text), size=9, color=GRAY)


def table(doc, headers, rows, widths, title=None, font_size=9, align_center=None):
    if title:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        set_run(p.add_run(title), size=9.5, bold=True, color=DARK)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    hdr = t.rows[0].cells
    for i, text in enumerate(headers):
        hdr[i].text = ''
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_run(p.add_run(str(text)), east='黑体', size=font_size, bold=True,
                color=RGBColor(0xFF, 0xFF, 0xFF))
        shade(hdr[i], '1F3A5F')
    for r_index, row in enumerate(rows):
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ''
            p = cells[i].paragraphs[0]
            p.alignment = (WD_ALIGN_PARAGRAPH.CENTER if (align_center is None or i in align_center)
                           else WD_ALIGN_PARAGRAPH.LEFT)
            set_run(p.add_run(str(value)), size=font_size)
            if r_index % 2 == 1:
                shade(cells[i], 'EEF3F8')
    for i, width in enumerate(widths):
        t.columns[i].width = Cm(width)
    for index, row in enumerate(t.rows):
        for i, cell in enumerate(row.cells):
            cell.width = Cm(widths[i])
        tr_pr = row._tr.get_or_add_trPr()
        cant_split = OxmlElement('w:cantSplit')
        cant_split.set(qn('w:val'), 'true')
        tr_pr.append(cant_split)
        if index == 0:                       # 跨页时重复表头
            header_flag = OxmlElement('w:tblHeader')
            header_flag.set(qn('w:val'), 'true')
            tr_pr.append(header_flag)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(doc, path, width_cm, caption_text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    caption(doc, caption_text)


def code_block(doc, lines):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.1
    p_pr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), 'F2F2F2')
    p_pr.append(shd)
    for index, line in enumerate(lines):
        run = p.add_run(line)
        set_run(run, ascii_font='Consolas', east='宋体', size=8.5)
        if index < len(lines) - 1:
            run.add_break()


def page_number_footer(doc):
    section = doc.sections[0]
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('第 ')
    set_run(run, size=9, color=GRAY)
    run = p.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'PAGE'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run(run, size=9, color=GRAY)
    run = p.add_run(' 页')
    set_run(run, size=9, color=GRAY)


# ---------------------------------------------------------------- 文档正文
def build():
    doc = Document()
    setup(doc)
    page_number_footer(doc)

    # 封面标题
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(4)
    set_run(p.add_run('LSB 信息隐藏实验报告'), east='黑体', size=22, bold=True, color=DARK)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    set_run(p.add_run('—— 轨道 B：附加②有损压缩与附加③剪裁鲁棒性'), east='黑体', size=13,
            bold=True, color=DARK)

    table(doc, ('项目', '内容'), (
        ('课程实验', 'LSB 信息隐藏（BMP LSB 隐写）'),
        ('本人分工', '轨道 B：附加② 抗有损压缩实验、附加③ 抗剪裁能力分析'),
        ('姓名 / 学号', '________________　/　________________'),
        ('同组分工', 'A：底座与附加①；B：附加②③；C：附加④与报告统稿'),
        ('完成日期', '2026-12-18'),
    ), (4.0, 11.5), font_size=9.5, align_center=(0,))

    para(doc, '本报告只覆盖本人负责的附加②（JPEG 往返，4 分）与附加③（剪裁，4 分），'
              '可直接并入小组实验报告的第 6 章；附加①与附加④分别由同组 A、C 负责，不在本报告范围内。',
         size=10)

    # 1 概述
    doc.add_heading('1　实验概述与结论', level=1)
    para(doc, '本实验在冻结的 BMP 解析器（bmp_lsb.py）之上，分别验证 LSB 隐写在两种几何/信号'
              '变化下的生存能力：一是经过有损压缩（24 位 BMP → JPEG → 24 位 BMP）后能否提取消息；'
              '二是图像被剪裁后能否提取消息。实验同时给出比特级误差、PSNR 与样本流模型，并做了'
              '系统编码器（GDI+，与 Windows 画图同源）的独立复核。')
    table(doc, ('实验', '操作方法', '一句话结论'), (
        ('附加② 有损压缩', '24 位真彩图嵌入 966 字节 → 另存 JPEG → 另存 24 位 BMP → 提取 → 比对',
         '质量 90、PSNR 42.9 dB 时 BER 0.486，966 字节仅 7 字节碰巧正确，不可还原；质量 25～100 全区间的 '
         'BER 均为 0.49～0.51，抗 JPEG 能力约为 0'),
        ('附加③ 剪裁', '对同一载体做 8 种剪裁后再按原长度提取、比对', '剪裁必然破坏消息：剪底部 16 行全毁，'
         '剪顶部 16 行完好；剪 1 行则消息整体平移 192 字节；左右剪 4 列即错位全毁；仅当剪掉的恰好是'
         '消息之后的部分时消息才完整'),
    ), (3.0, 6.0, 7.0), font_size=9, align_center=(0,))
    para(doc, '两条结论都与具体实现无关：LSB 的信息位于 DCT 量化误差和舍入误差之下，任何有损重编码'
              '都会把它抹掉；剪裁则改变了像素与比特的对应关系。要抵抗这两种攻击，必须改变嵌入方式'
              '（冗余、纠错、换域），而不是调整 LSB 的参数。')

    # 2 环境与素材
    doc.add_heading('2　实验环境、素材与指标', level=1)
    doc.add_heading('2.1　运行环境与合规说明', level=2)
    bullet(doc, 'Python 3.10.11（Windows），仅用标准库完成 BMP 解析、剪裁、比特比对与 JPEG 编解码。')
    bullet(doc, '未使用任何现成图像库：隐写与提取仍走 bmp_lsb.py 的手写字节操作；'
                'JPEG 往返所需编码器由 tools/jpeg_roundtrip.py 用标准库自行实现'
                '（RGB→YCbCr、4:2:0 盒式下采样、8×8 浮点 DCT、IJG 量化表、Z 字形、标准霍夫曼表、0xFF 填充）。')
    bullet(doc, 'Pillow 仅在开发期作为“外部裁判”用于交叉验证（比对解码结果），不进入提交代码；'
                'matplotlib 只用于画报告插图。')
    bullet(doc, '沿用任务 0 约定：不修改 bmp_lsb.py，逐样本遍历一律用 BMP.positions() 与 BMP.value()；'
                'main.py、gui.py 未改动。')

    doc.add_heading('2.2　测试图与载荷', level=2)
    table(doc, ('图', '尺寸 / 位深', '容量', '用途'), (
        ('合成场景图（种子 2026，demo_robustness.make_scene）', '512×512 / 24 位', '98 304 B', '主实验图'),
        ('samples/color256.bmp', '256×256 / 24 位', '24 576 B', '换图对照'),
    ), (6.2, 3.2, 2.3, 3.0), font_size=9)
    para(doc, '教师素材目录不在本机（tools/bmp_probe.py 会报未找到素材目录），因此主图用固定种子生成：'
              '低频彩色渐变（模拟平滑场景）加每像素 ±3 的颗粒噪声。颗粒让每个像素的 LSB 接近随机——'
              '否则大片平滑区域的 LSB 恒为 0，会让统计失真。任何机器重跑都得到同一张图。')
    para(doc, '载荷为 966 字节 UTF-8 文本（demo_robustness.py 的 PAYLOAD），约为容量的 1%。'
              '嵌入后载体 PSNR 71.22 dB、修改样本比例 0.5%。选 1% 而非满容量，是为了让剪裁实验'
              '能看清“消息只占样本流开头一小段”这一事实；JPEG 质量实验的结论与载荷大小无关。')

    doc.add_heading('2.3　评价指标', level=2)
    table(doc, ('指标', '定义', '判读'), (
        ('BER', '逐比特比对原消息与提取结果，不同比特数 ÷ 比对比特数', '0 完好；0.5 完全随机'),
        ('正确字节', '提取结果中与原消息逐字节相同的个数', '偶然正确，不等于可读'),
        ('最长正确前缀', '从第 1 字节起连续正确的字节数', '越大说明消息开头保留得越完整'),
        ('偏移处可恢复', '整行剪裁导致消息整体平移后，在正确偏移上能恢复的字节数', '由样本流模型预测'),
        ('PSNR', '10·log10(255²/MSE)，只在同尺寸图之间可算', '衡量“看起来像不像”，与能否提取无关'),
    ), (2.8, 8.2, 5.0), font_size=9)

    # 3 附加②
    doc.add_heading('3　附加②：抗有损压缩实验（4 分）', level=1)
    doc.add_heading('3.1　原理', level=2)
    para(doc, 'LSB 方案在每个样本（256 灰度值或 24 位图的 B、G、R 分量）的最低位写 1 个比特，'
              '消息 966 字节共 7728 个比特，按 MSB→LSB、沿文件像素行顺序写入。JPEG 编码则对 8×8 块'
              '做 DCT，把系数除以量化步长取整，4:2:0 还先把 2×2 像素的色度取平均，解码时逆变换回像素。'
              '设原像素为 x、解码重建为 x̂，即使系数量化只差 1，逆变换后的像素误差也在 ±1～±3 级；'
              '实测往返图最大误差 8 级、MSE 3.34（PSNR 42.9 dB）。LSB 携带的信息恰恰是 ±1 级的差别，'
              '重建误差比它大一个数量级，因此“LSB 被正确保留”只剩下“误差恰为 0 且奇偶不变”这一种情况，'
              '概率约为 1/2。')

    doc.add_heading('3.2　操作方法', level=2)
    para(doc, '手工路径（与作业原文“画图另存”一致）：', first_line=True)
    numbered(doc, '运行 python -X utf8 demo_robustness.py，生成 outputs/B/carrier_hidden.bmp（已嵌入 966 字节）。')
    numbered(doc, '画图打开 carrier_hidden.bmp，另存为 JPEG（画图默认质量）。')
    numbered(doc, '关闭并重新打开该 JPEG，另存为 24 位 BMP，得到 carrier_back.bmp。')
    numbered(doc, '按原长度 966 提取并查看十六进制（main.py extract 会按 UTF-8 解码，乱码会直接报错）：')
    code_block(doc, [
        'python -X utf8 -c "from bmp_lsb import BMP; '
        "print(BMP.open(r'carrier_back.bmp').extract(966)[:24].hex(' '))\"",
    ])
    numbered(doc, '与原文比较，记录 BER；本报告以表格与 BER 曲线记录结果（可另附终端截图）。')
    para(doc, '自动路径（批量、可重复）：')
    code_block(doc, [
        'python -X utf8 tools/jpeg_roundtrip.py --input outputs/B/carrier_hidden.bmp \\',
        '    --jpeg outputs/B/jpeg_q90_420.jpg --bmp outputs/B/jpeg_back_q90.bmp --quality 90',
        'python -X utf8 demo_robustness.py      # 一次跑完 6 个质量 + 8 个比特平面 + 8 种剪裁',
    ])
    para(doc, 'tools/jpeg_roundtrip.py 只负责复现“另存 JPEG→解码回 BMP”这一步：编码端实现 JFIF 全范围 '
              'YCbCr、4:2:0/4:4:4、浮点 DCT、IJG 质量缩放量化与标准霍夫曼表；解码端支持 4:4:4/4:2:2/4:2:0 '
              '基线流与重启标记，遇到渐进式（SOF2）直接报错，不静默给出错误结果。')
    code_block(doc, [
        '$ python -X utf8 tools/jpeg_roundtrip.py --help',
        '  --input INPUT  输入的 24 位 BMP      --jpeg JPEG  输出 JPEG',
        '  --decode JPEG  解码 JPEG 为 BMP      --bmp BMP   输出 BMP',
        '  --quality 90 (1~100)                --subsampling {420,444}',
    ])
    figure(doc, FIGS / 'ch6_jpeg_view.jpg', 15.4,
           '图 3-1　原始场景图、LSB 载体（966 字节，PSNR 71.2 dB）与 JPEG 往返图（质量 90，PSNR 42.9 dB）肉眼几乎无差别')

    doc.add_heading('3.3　实验结果', level=2)
    para(doc, '（1）质量阶梯（512×512，4:2:0，载荷 966 B）')
    table(doc, ('JPEG 质量', 'JPEG 体积', '往返图 PSNR', 'BER', '正确字节', '完整提取'), (
        ('100', '135 KiB', '44.72 dB', '0.5071', '6/966', '否'),
        ('95', '41 KiB', '43.21 dB', '0.5003', '4/966', '否'),
        ('90', '24 KiB', '42.89 dB', '0.4858', '7/966', '否'),
        ('75', '11 KiB', '42.16 dB', '0.5001', '5/966', '否'),
        ('50', '8 KiB', '40.36 dB', '0.4917', '2/966', '否'),
        ('25', '6 KiB', '36.91 dB', '0.4960', '4/966', '否'),
    ), (2.2, 2.4, 2.8, 2.0, 2.4, 2.2), title='表 3-1　JPEG 质量对提取结果的影响',
        font_size=9.5)
    para(doc, '质量 90 时 JPEG 仅为原 BMP（786 486 B）的 3.0%；质量越高 PSNR 越好，但 BER 始终在 0.5 附近。')

    para(doc, '（2）对照实验')
    table(doc, ('实验', '结果'), (
        ('质量 90、4:4:4（不做色度下采样）', 'JPEG 34 843 B，BER 0.4934，不可还原'),
        ('samples/color256.bmp（彩虹渐变），质量 90', 'PSNR 19.50 dB，BER 0.5126，不可还原'),
        ('字节复制的 BMP（C1 原图对照，不经 JPEG）', 'BER 0，完整还原（破坏来自 JPEG，不是工具链）'),
        ('系统 GDI+（画图同源）质量 90 往返', 'BER 0.4994，正确字节 3/966，PSNR 42.40 dB'),
    ), (7.2, 8.3), title='表 3-2　对照实验与系统编码器复核', font_size=9.5)
    para(doc, '4:4:4 对照排除了“色度下采样是唯一原因”的解释：不做下采样，量化与舍入照样把 LSB 抹平。'
              'GDI+ 复核则说明结论不依赖我们自己写的 JPEG 实现。')

    para(doc, '（3）比特平面阶梯（质量 90，256×256 图）')
    table(doc, ('嵌入平面', 'BER', '完整提取', '载体 PSNR', '最大像素误差'), (
        ('0（LSB）', '0.4920', '否', '65.25 dB', '1'),
        ('1', '0.4988', '否', '59.20 dB', '2'),
        ('2', '0.4793', '否', '53.20 dB', '4'),
        ('3', '0.4331', '否', '47.12 dB', '8'),
        ('4', '0.4019', '否', '41.13 dB', '16'),
        ('5', '0.3437', '否', '35.15 dB', '32'),
        ('6', '0.3100', '否', '29.01 dB', '64'),
        ('7', '0.2928', '否', '23.06 dB', '128'),
    ), (2.8, 2.2, 2.2, 3.0, 3.2), title='表 3-3　不同比特平面的 JPEG 生存情况',
        font_size=9.5)
    figure(doc, FIGS / 'ch6_jpeg_quality_curve.png', 13.5,
           '图 3-2　质量越高 PSNR 越好，BER 始终贴着 0.5（双纵轴）')
    figure(doc, FIGS / 'ch6_bit_plane_ladder.png', 13.5,
           '图 3-3　比特平面越高越抗 JPEG，代价是像素改动成倍增大')

    doc.add_heading('3.4　结果分析', level=2)
    para(doc, '（1）为什么 LSB 在有损压缩后必然失效。质量 90 时亮度量化表最小步长为 1、常用中频 2～6、'
              '高频可达 10 以上，色度表更大；量化误差经逆变换后变成每个像素 ±1～±8 的重建误差。'
              'LSB 把信息放在 ±1 级的差别上，重建误差把它覆盖成随机值，于是 BER ≈ 0.5。'
              '质量 100 时量化表全为 1，但 DCT/IDCT 的浮点舍入仍然存在，BER 依旧 0.5071。')
    para(doc, '（2）PSNR 高不等于消息还在。质量从 25 提到 100，PSNR 从 36.9 dB 升到 44.7 dB'
              '（主观上从“略有块效应”到“看不出差别”），BER 却一直在 0.5 上下抖动。PSNR 是像素级平均'
              '误差，允许误差均匀分布；提取却要求每个承载比特的像素精确到 1 级。966 字节 = 7728 个比特，'
              '只要错 1 个比特，对应字节就废了。即使单比特存活率高达 99%，7728 个比特全对的概率也只有 '
              '0.99^7728 ≈ 10^-34。')
    para(doc, '（3）色度下采样不是唯一原因。4:4:4 对照的 BER 0.4934 否定了“JPEG 破坏 LSB 只是色度下采样”'
              '的误解：不做下采样，量化与舍入照样把 LSB 抹平。4:2:0 只是让色度通道误差更大，不是必要条件。')
    para(doc, '（4）比特平面：用可见失真换鲁棒性。把消息放到更高比特平面，BER 单调降到 0.29（平面 7），'
              '但载体 PSNR 从 65.25 dB 掉到 23.06 dB，最大像素误差 128 级，已是肉眼可见的马赛克；'
              '且平面 7 仍不能完整提取。提高比特平面不是可行改进，除非同时加纠错码。')
    para(doc, '（5）小结。JPEG 质量 25～100、4:2:0 与 4:4:4、本工具与系统编码器，BER 全部在 0.49～0.53。'
              '任何“微信/QQ 发图、网盘压缩、截图另存”的链条都会让 LSB 载体失效；载体必须以 BMP/PNG '
              '等无损格式原样传输。')

    # 4 附加③
    doc.add_heading('4　附加③：抗剪裁能力分析（4 分）', level=1)
    doc.add_heading('4.1　原理：样本流模型', level=2)
    para(doc, '这是理解全部剪裁结果的关键。BMP.positions() 的遍历顺序是：按文件里的行顺序，从第 1 行'
              '像素开始；正高度 BMP 的第 1 行是图像最底下一行（自下而上存储）；行内从左到右，24 位图'
              '每个像素按 B、G、R 三个样本；行末填充字节不参与。于是嵌入的比特流从“图像左下角”开始'
              '向右、向上铺开。设每行样本数 S = 3W：')
    bullet(doc, '剪掉底部 b 行 = 从流头删掉 bS 个比特；剪掉顶部 t 行 = 从流尾删掉 tS 个比特。')
    bullet(doc, '字节能否存活还取决于对齐：只有当 bS 是 8 的倍数时，剩下的比特才仍按原字节边界分组，'
                '即 3W mod 8 = 0 ⇔ W mod 8 = 0。')
    para(doc, '512 满足这个条件（3×512 = 1536 = 192×8），所以“整行剪裁”仍字节对齐，消息只是整体平移'
              '192b 字节；4、12 这类宽度不满足，剪 1 行就把所有字节拆散。')

    doc.add_heading('4.2　操作方法', level=2)
    para(doc, '剪裁在图像坐标中定义：保留矩形 (left, top, width, height)，其余剪掉，再另存为 BMP。'
              '因为冻结的解析器只接受宽度为 4 的倍数的 BMP（docs/接口约定.md），裁剪宽度只取 4 的倍数；'
              '这不影响结论，但作为实验约束如实写明。手工版就是在画图里选中区域→裁剪→另存为 BMP，'
              '效果与 robustness.crop() 等价。')
    table(doc, ('编号', '剪裁方式', '保留矩形 (left, top, width, height)'), (
        ('C1', '原图对照', '(0, 0, 512, 512)'),
        ('C2', '剪掉底部 16 行', '(0, 0, 512, 496)'),
        ('C3', '剪掉顶部 16 行', '(0, 16, 512, 496)'),
        ('C4', '剪掉底部 1 行', '(0, 0, 512, 511)'),
        ('C5', '剪掉左侧 4 列', '(4, 0, 508, 512)'),
        ('C6', '剪掉右侧 4 列', '(0, 0, 508, 512)'),
        ('C7', '中心裁剪 256×256', '(128, 128, 256, 256)'),
        ('C8', '只留底部 16 行', '(0, 496, 512, 16)'),
    ), (1.6, 5.2, 8.7), title='表 4-1　8 种剪裁方式', font_size=9.5)
    para(doc, '实验用 robustness.crop() 完成：按行搬运像素、重建文件头（bfSize、宽、高、biSizeImage），'
              '产物是正高度的标准 BMP，可直接 BMP.open。')

    doc.add_heading('4.3　实验结果', level=2)
    table(doc, ('剪裁', '剪后容量', '流头位移', 'BER', '最长正确前缀', '偏移处可恢复', '完整提取'), (
        ('C1 原图', '98 304 B', '0', '0.0000', '966/966', '966/966', '是'),
        ('C2 剪掉底部 16 行', '95 232 B', '3 072 B', '0.4966', '0', '0/966', '否'),
        ('C3 剪掉顶部 16 行', '95 232 B', '0', '0.0000', '966/966', '966/966', '是'),
        ('C4 剪掉底部 1 行', '98 112 B', '192 B', '0.4519', '0', '774/966', '否'),
        ('C5 剪掉左侧 4 列', '97 536 B', '—（不对齐）', '0.4577', '0', '—', '否'),
        ('C6 剪掉右侧 4 列', '97 536 B', '—（不对齐）', '0.3568', '190/966', '—', '否'),
        ('C7 中心 256×256', '24 576 B', '—（不对齐）', '0.5089', '0', '—', '否'),
        ('C8 只留底部 16 行', '3 072 B', '0', '0.0000', '966/966', '966/966', '是'),
    ), (3.0, 1.9, 1.7, 1.6, 1.9, 1.9, 1.4), title='表 4-2　剪裁后的提取结果', font_size=8.5)
    para(doc, '“偏移处可恢复”由样本流模型预测：8 个用例中 5 个可预测的用例，预测值与实测值完全一致。')

    table(doc, ('宽度 W', '每行样本数 3W', '是 8 的倍数', '剪 1 行位移', '可恢复字节', 'BER'), (
        ('4', '12', '否', '12 样本', '0/4', '0.4688'),
        ('8', '24', '是', '24 样本（3 B）', '1/4', '0.4688'),
        ('12', '36', '否', '36 样本', '0/4', '0.5625'),
    ), (1.8, 2.6, 2.1, 2.8, 2.3, 2.2),
        title='表 4-3　宽度决定整行剪裁后是否还能保持字节对齐（24 位小图，消息 ABCD）',
        font_size=9.5)
    figure(doc, FIGS / 'ch6_crop_view.jpg', 11.5,
           '图 4-1　原图与三种剪裁（剪掉底部 16 行、剪掉顶部 16 行、中心裁剪 256×256）')

    doc.add_heading('4.4　结果分析', level=2)
    para(doc, '（1）顶部与底部不对称。表 4-2 里最反直觉的是 C2 与 C3：同样剪 16 行，剪底部消息全毁，'
              '剪顶部消息完好。原因是 BMP 自下而上存储，样本流从图像底部开始，消息占流开头的 7728 个比特：'
              '剪底部删掉流头，消息开头被删；剪顶部删掉流尾，消息整段还在。这不是“算法偏心”，而是'
              '存储方向造成的方向不对称；把第 2 章的“扫描方向”结论与本章的样本流模型连起来，'
              '就能预测任意矩形剪裁的结果。')
    para(doc, '（2）整行剪裁：消息整体平移。C4 只剪 1 行（192 字节），消息前 192 字节被删掉，剩下的 '
              '774 字节内容没变、只是提前了 192 字节；在正确偏移上能恢复 774/966（模型预测 774，'
              '实测 774）。C2 的位移 3072 字节已超过消息长度 966，于是全丢。一般地，整行剪裁后'
              '可恢复字节数为 max(0, L − 192b)，其中 L 为消息长度、b 为剪掉的行数；对任意 W 为 8 倍数的'
              '图，把 192 换成 3W/8 即可。')
    para(doc, '（3）左右剪裁：字节被拆散。C5、C6 只剪 4 列，删除不到 1% 的像素，却几乎毁掉全部消息。'
              '原因不是“删得多”，而是每行保留段都整体左移 12 个样本：第 1 行剩下 1524 个样本，'
              '第 2 行从原来第 1548 个样本接着排，比特流被错位拼接，此后每个字节都由两行不相邻的比特拼成。'
              'C6 还保留 190 字节前缀，是因为消息前 190 字节正好都落在第 1 行内（1524/8 = 190.5），'
              '而消息共 966 字节、跨 6 行，后面 5 行全部错位。中心裁剪 C7 同时位移 + 错位，BER 0.509，'
              '与随机无异。')
    para(doc, '（4）剪裁后的容量变化。剪裁会改变容量（表 4-2 第 2 列），但提取时程序按新图从头读，'
              '不会知道原图被剪过。“容量变小”从来不是问题，“位置变了”才是。若要剪裁后恢复，必须把'
              '同步信息（长度、块号、同步码）也冗余地嵌进去，而 LSB 连位置都保不住，更谈不上保同步信息。')
    para(doc, '（5）小结。除“剪掉的恰好是消息之后的部分”外，任何剪裁都会破坏消息；左右剪裁删 1% 的'
              '像素就足以全毁；整行剪裁是否保对齐取决于 3W mod 8。')

    # 5 实现
    doc.add_heading('5　数据结构与程序实现', level=1)
    doc.add_heading('5.1　数据结构', level=2)
    para(doc, '本部分不新增隐写数据结构，沿用 bmp_lsb.py 中冻结的 BMP 数据类：')
    table(doc, ('字段', '含义', '本章用法'), (
        ('data / offset / stride / width / signed_height / bpp / palette', 'BMP 原始字节与解析结果',
         '剪裁按行复制原始像素字节并改写文件头；不碰调色板语义'),
        ('positions() / value(pos)', '按文件存储顺序遍历样本、读取灰度或颜色分量', '位平面实验逐样本写/读，'
         '保证 8 位图按调色板反查'),
        ('embed(payload) / extract(length)', '冻结的 LSB 嵌入/提取', '全部端到端实验直接调用'),
    ), (6.2, 4.6, 4.9), font_size=9, align_center=(0,))
    para(doc, '剪裁产物始终写成正高度 BMP（自下而上），文件头四个字段改写：bfSize = offset + 像素区长度，'
              'biWidth = width，biHeight = height，biSizeImage = 像素区长度；8 位图连同调色板原样保留。')

    doc.add_heading('5.2　模块与主要函数', level=2)
    table(doc, ('文件（行数 / 代码行）', '主要函数与作用'), (
        ('robustness.py（279 / 149）', 'crop：按矩形剪裁并重建 BMP；crop_layout：用样本流参数描述剪裁；'
         'compare_payload：比特级 BER、正确字节、前后缀；embed_at_plane / extract_at_plane：任意比特平面；'
         'jpeg_survival / jpeg_bit_plane_table / crop_survival：三组实验矩阵'),
        ('tools/jpeg_roundtrip.py（718 / 593）', 'scaled_tables：IJG 质量缩放；encode_bmp_to_jpeg / decode_jpeg：'
         '基线 JPEG 编解码（4:2:0 / 4:4:4）；jpeg_roundtrip：BMP→JPEG→BMP；命令行可单独转换'),
        ('demo_robustness.py（330 / 260）', 'make_scene：固定种子场景图；main：跑全部实验、打印表格、生成 4 张图与 results.json'),
        ('tests/test_robustness.py（280 / 223）', '24 项单元测试：剪裁剪像素、样本流模型、比特比对、位平面、'
         'JPEG 标记/质量/采样/尺寸、渐进式拒绝、端到端流程'),
    ), (5.2, 10.5), font_size=9, align_center=(0,))
    para(doc, '嵌入/提取流程：写消息（Lsb 载体）→ 另存 BMP → 画图/工具转 JPEG → 重开另存 24 位 BMP → '
              '按原长度 extract → compare_payload(BER)；剪裁流程：写消息 → crop 保留矩形 → 按 min(原长度, '
              '新容量) extract → compare_payload，并用 crop_layout 的预测值核对。')

    # 6 验证
    doc.add_heading('6　测试、复核与复现', level=1)
    table(doc, ('校验项', '结果'), (
        ('本工具编码 → Pillow 解码 vs 本工具解码（512×512，q90/4:2:0）', 'PSNR 51.46 dB，最大差 2 级'),
        ('Pillow 编码 → 本工具解码 vs Pillow 解码（3 组质量/采样）', 'PSNR 51.4～52.0 dB，最大差 ≤ 16 级（4:2:0 边缘块）'),
        ('系统 GDI+（画图同源）质量 90 往返 → 提取', 'BER 0.4994，正确字节 3/966，PSNR 42.40 dB'),
        ('本工具解码 vs 系统解码同一 JPEG', 'PSNR 51.40 dB，最大差 3 级'),
        ('单元测试', '新增 24 项全过；全量 55 项通过（6 项教师素材测试因素材目录不在本机自动跳过）'),
    ), (8.2, 7.5), title='表 6-1　外部校验与测试结果', font_size=9.5)
    para(doc, '复现命令（项目根目录）：')
    code_block(doc, [
        'python -X utf8 demo_robustness.py                      # 全部表格数据 + 4 张图',
        'python -X utf8 -m unittest tests.test_robustness -v    # 本章 24 项测试',
        'python -X utf8 -m unittest discover -s tests           # 全量 55 项',
        'python -X utf8 tools/jpeg_roundtrip.py --input outputs/B/carrier_hidden.bmp \\',
        '    --jpeg outputs/B/jpeg_q90_420.jpg --bmp outputs/B/jpeg_back_q90.bmp --quality 90',
    ])
    para(doc, '产物：outputs/B/carrier_scene.bmp、carrier_hidden.bmp、jpeg_q90_420.jpg、jpeg_back_q90.bmp、'
              'paint_q90.jpg、paint_back.bmp、jpeg_quality_curve.png、bit_plane_ladder.png、jpeg_view.png、'
              'crop_view.png、results.json（outputs/ 被 .gitignore 排除）；文档插图在 docs/figs/。')

    # 7 结论
    doc.add_heading('7　结论与改进方向', level=1)
    para(doc, '（1）附加②结论：LSB 完全不能抵抗有损压缩。质量 25～100、4:2:0 与 4:4:4、自写与系统编码器，'
              'BER 全部落在 0.49～0.53，消息不可还原；PSNR 再高也不能挽救 LSB。')
    para(doc, '（2）附加③结论：LSB 不能抵抗剪裁。整行剪裁会使消息整体平移（剪 1 行移 192 字节），'
              '顶部与底部不对称源于 BMP 自下而上的存储方向；左右剪裁会打乱字节对齐，删 1% 像素就足以全毁。')
    para(doc, '（3）改进方向（不要求实现）：冗余与纠错（同比特重复取多数，或 RS/BCH 纠错码）；'
              '块级重复 + 块号，剪裁后只要有一块完整存活即可恢复；换域嵌入（DCT 中低频、DWT 低频、扩频水印）；'
              '最现实的一条工程建议是载体必须以无损格式传输。')

    doc.save(OUT)
    print(f'已生成：{OUT}')


if __name__ == '__main__':
    build()
