"""将提示词对比说明 Markdown 转换为 DOCX"""
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

doc = Document()

# 页面设置
for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

style = doc.styles['Normal']
font = style.font
font.name = '宋体'
font.size = Pt(11)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')


def add_quote(text):
    """添加引用块"""
    bq = doc.add_paragraph()
    bq.style = doc.styles['Intense Quote']
    bq.text = text
    return bq


def add_bullet(text):
    """添加无序列表项"""
    return doc.add_paragraph(text, style='List Bullet')


def add_table(headers, data):
    """添加表格"""
    rows = len(data) + 1
    cols = len(headers)
    table = doc.add_table(rows=rows, cols=cols, style='Light Grid Accent 1')
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = h
        for p in cell.paragraphs:
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(10)
    for i, row_data in enumerate(data):
        for j, val in enumerate(row_data):
            cell = table.rows[i + 1].cells[j]
            cell.text = val
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(10)
    doc.add_paragraph('')
    return table


def add_separator():
    doc.add_paragraph('—' * 40)


# ============ 标题 ============
title = doc.add_heading('暖通智能体 · 搜索要求提示词对比与修改说明', level=0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_separator()

# ============ 条款 4.2 ============
doc.add_heading('条款 4.2：创新性/产品技术指向', level=1)

doc.add_heading('原版（用户输入）', level=2)
add_quote(
    '创新性 / 产品技术指向（至少满足 1 条）：包含词：新型、创新、突破、首台、首次、'
    '升级、下一代、高效、智能，或明显指向具体产品型号 / 技术方案 / 工程案例，或属于：'
    '专利、论文、产品发布、项目验收、示范工程；'
)

doc.add_heading('问题', level=2)
add_bullet(
    '"高效""智能"是万能词，几乎所有技术文章都会出现，'
    '导致该条件对 90%+ 的结果通过，失去筛选意义。'
)
add_bullet(
    '"明显指向具体产品型号/技术方案/工程案例"在纯规则系统中不可判断。'
    '当前系统是基于词匹配的提取式摘要，没有语义理解能力，'
    '判断"一段文字是否指向工程案例"需 LLM 或分类器，规则做不到。'
)
add_bullet(
    '"专利/论文/产品发布/项目验收"同样依赖内容类型识别，正文级别的分类不可靠。'
)

doc.add_heading('修改版', level=2)
add_quote(
    '创新性 / 产品技术指向（加分制，max +2.0，不设硬通过线）：\n\n'
    '强指向词（单独命中即生效）：新型、首台、首次、下一代、示范工程、示范项目、验收通过、验收；\n\n'
    '条件指向词（需伴随数值/型号/具体信息才计入）：突破、升级、创新 —— 验证方式：'
    '文本中同时出现数字+单位（如 10kW、80℃、30%）、技术型号（如 R410A、COP5）、'
    '或"型号：XXX"等具体规格；\n\n'
    '专利/产品硬标识（单独命中即生效）：专利号、发明专利、实用新型、CNxxxxxxxx、'
    'DOI、项目编号、验收报告、产品发布会、示范工程；\n\n'
    '通用技术形容词（高效、智能、先进、优化、新一代）—— 单独命中不视为满足创新性，'
    '仅给予微量正反馈（+0.1）；\n\n'
    '注意：本条采用加分制叠加，非一票否决。即使创新性得分为零，结果仍正常参与排序，'
    '仅排在同等相关但有创新信号的结果之后。'
)

add_separator()

# ============ 条款 4.3 ============
doc.add_heading('条款 4.3：时效性约束', level=1)

doc.add_heading('原版（用户输入）', level=2)
add_quote(
    '时效性硬约束：内容时间 ≥ 2024-01-01，无明确时间或超过 3 年的 '
    '→ 不优先采用（除非极度稀缺）；'
)

doc.add_heading('问题', level=2)
add_bullet(
    '大多数网页没有明确发布日期。测试显示，抓取的正文中能可靠提取到日期的页面不足 30%。'
    '若"无明确时间 → 不优先采用"，大量高质量页面会被误杀。'
)
add_bullet(
    '"除非极度稀缺"无法量化。程序不知道"几个算稀缺"，这是一个需人工判断的模糊条件。'
)
add_bullet(
    '搜索引擎（Bing/DuckDuckGo）本身不支持按日期过滤参数。'
    '无法在搜索阶段限定时间范围，只能在抓取后从页面内容中提取，而提取本身不完全可靠。'
)
add_bullet(
    '若与 4.2 叠加为 AND 关系，极可能造成零结果。'
)

doc.add_heading('修改版', level=2)
add_quote(
    '时效性参考（软约束，加分制而非淘汰制，max +0.5）：\n\n'
    '- 若能提取到明确发布日期且 ≥ 2024-01-01 → 相关性总分 +0.5；\n'
    '- 若能提取到明确发布日期但早于 2024-01-01 → 不加分，在同分结果中排在后位；\n'
    '- 若无法提取日期 → 不加分不扣分，正常参与排序；\n\n'
    '日期提取来源：HTML meta 标签（pubdate / article:published_time）→ '
    '正文文本（"2024年6月1日" / "2024-06-01"）→ 标题 → 摘要，按优先级依次回退；\n\n'
    '注意：时效性为软约束，不设硬通过线。无日期的优质内容不会因此被淘汰。'
)

add_separator()

# ============ 条款 5 ============
doc.add_heading('条款 5：强制排除', level=1)

doc.add_heading('原版（用户输入）', level=2)
add_quote(
    '强制排除无效页面：以下类型直接丢弃：首页、登录页、搜索中间页，广告页、无正文页面，'
    '完全不相关页面，站点导航页、纯目录页、纯跳转页，纯基础科普 / 无时间信息的通用介绍页'
)

doc.add_heading('问题', level=2)
add_bullet(
    '"纯基础科普/无时间信息的通用介绍页"无法用规则自动判定。'
    '这是内容质量判断，非 URL 或标题模式。百度百科、维基百科是典型科普来源，'
    '但往往是用户需要的权威基础信息，一刀切排除不合理。'
)

doc.add_heading('修改版', level=2)
add_quote(
    '强制排除无效页面（硬排除，直接丢弃）：首页、登录页、搜索中间页、广告页、无正文页面、'
    '完全不相关页面、站点导航页、纯目录页、纯跳转页；\n\n'
    '降权页面（保留但排在最后）：纯基础科普/通用介绍页（标题含"什么是""基础知识"'
    '"入门""科普""基本概念" 且来源非政府/高校/研究机构）→ 不被丢弃，但排序权重降至末尾。'
)

add_separator()

# ============ 条款 4.0 逻辑关系 ============
doc.add_heading('条款 4.0：逻辑关系（新增，原版缺失）', level=1)

doc.add_heading('问题', level=2)
add_quote(
    '原版未明确 4.1～4.5 之间的逻辑关系。如果按字面理解为 AND 关系，'
    '则"同时满足基础相关性 + 创新性 + 时效性"会因后两个维度的不可靠性导致结果枯竭。'
)

doc.add_heading('修改版（新增）', level=2)
doc.add_paragraph('4. 相关性 + 创新性 + 时效性筛选')
doc.add_paragraph('三者采用加分制叠加，不采用一票否决：')

add_table(
    ['维度', '权重', '说明'],
    [
        ['基础相关性', 'max +4.0', 'query 词命中标题/摘要/正文'],
        ['创新性/技术指向', 'max +2.0', '强指向词、专利/产品标识、条件指向词+规格验证'],
        ['时效性', 'max +0.5', '日期提取，≥2024 加分'],
        ['来源可信度', 'max +2.0', '政府/高校/研究机构/行业协会/头部企业/科技媒体'],
        ['扩展词辅助', 'max +0.5', '扩展词命中给予微量加分，不替代原 query'],
    ],
)

doc.add_paragraph('最终按总分排序，不设硬通过线。确保不同 query 均能得到可用数量的结果。')
add_separator()

# ============ 条款 4.4 vs 4.5 ============
doc.add_heading('条款 4.4 vs 4.5：分类调整', level=1)

doc.add_heading('原版结构', level=2)
doc.add_paragraph('4.4 来源可信度加权：政府/高校/...')
doc.add_paragraph('5. 强制排除无效页面：...')
doc.add_paragraph('来源可信度夹在中间，换页排除独立成章，"降权"概念不存在。')

doc.add_heading('修改版结构', level=2)
doc.add_paragraph('4. 多维评分体系（加分制叠加）')
add_bullet('4.1 基础相关性')
add_bullet('4.2 创新性/技术指向')
add_bullet('4.3 时效性参考')
add_bullet('4.4 来源可信度加权')
add_bullet('4.5 扩展词辅助')
doc.add_paragraph('5. 排除与降权')
add_bullet('5.1 强制排除（硬排除，直接丢弃）：首页、登录页...')
add_bullet('5.2 降权（保留但排末尾）：纯基础科普页（非权威来源）')

add_separator()

# ============ 完整优化后提示词 ============
doc.add_heading('完整优化后提示词（第四节）', level=1)

p = doc.add_paragraph()
run = p.add_run('1. 真实联网检索')
run.bold = True
doc.add_paragraph(
    '必须真实联网，不能假装联网，不能读取本地预置数据，不能输出伪造搜索结果。'
)

p = doc.add_paragraph()
run = p.add_run('2. 多 query 差异化验证')
run.bold = True
doc.add_paragraph(
    '至少验证以下两个 query：热泵；太阳能。要求：两次结果标题列表明显不同；'
    '两次来源域名分布可以不同；两次总结小报内容明显不同；不能仅顺序不同而内容本质相同。'
)

p = doc.add_paragraph()
run = p.add_run('3. 可配置数量参数')
run.bold = True
doc.add_paragraph(
    '允许手动设置：search_top_n = 20，read_top_k = 8。前后端均支持，不能写死为 1 或 5 条。'
)

p = doc.add_paragraph()
run = p.add_run('4. 多维评分体系（加分制叠加，不采用一票否决）')
run.bold = True
doc.add_paragraph('')

add_table(
    ['维度', '满分', '说明'],
    [
        [
            '基础相关性', '+4.0',
            'query 完整命中标题 +3；分词命中标题 +2×N；命中摘要 +1×N；命中正文 +0.5×N',
        ],
        [
            '创新性/技术指向', '+2.0',
            '强指向词（新型/首台/首次/下一代/示范/验收）+0.4×N；'
            '条件指向词（突破/升级/创新）需伴随数值/型号/规格才计入 +0.3×N；'
            '专利/产品硬标识（专利号/CNxxxxxx/DOI/项目编号/验收报告） +0.3×N；'
            '通用形容词（高效/智能/先进）单独不生效，仅给 +0.1',
        ],
        [
            '时效性', '+0.5',
            '提取到日期且 ≥ 2024-01-01 → +0.5；早于2024 → 不加分；无日期 → 不加分不扣分',
        ],
        [
            '来源可信度', '+2.0',
            '政府 0.90×2 / 教育 0.85×2 / 研究 0.80×2 / '
            '组织 0.70×2 / 行业 0.65×2 / 新闻 0.60×2 / 综合 0.50×2',
        ],
        [
            '扩展词辅助', '+0.5',
            '热泵→高温热泵/磁悬浮热泵/CO₂热泵；太阳能→钙钛矿/光热+储能/BIPV；仅辅助加分不替代原词',
        ],
    ],
)

p = doc.add_paragraph()
run = p.add_run('5. 排除与降权')
run.bold = True
add_bullet(
    '硬排除（直接丢弃）：登录页、注册页、搜索中间页、广告页、无标题/无摘要页、'
    '站点导航页、纯目录页、纯跳转页、404/403 错误页；'
)
add_bullet(
    '降权（保留但排至末尾）：纯基础科普介绍页（标题含"什么是""基础知识""入门""科普" '
    '且来源非 gov/edu/研究机构）。'
)

p = doc.add_paragraph()
run = p.add_run('6. query 理解必须是通用的（不允许针对热泵/太阳能写死）')
run.bold = True
doc.add_paragraph(
    'query 理解必须动态影响：搜索关键词生成、结果评分、总结内容结构。'
    '不允许出现 if query == "热泵" then 特殊逻辑 的硬编码。'
    '扩展词表为通用数据，新增主题时仅需追加词表条目而非修改评分逻辑。'
)

add_separator()

# ============ 修改要点对照表 ============
doc.add_heading('修改要点对照表', level=1)

add_table(
    ['项目', '原版', '修改版', '原因'],
    [
        ['创新性关键词', '含"高效""智能"', '"高效""智能"降为通用词（仅 +0.1）', '避免万能词使条件失效'],
        ['条件指向词验证', '无条件', '"突破/升级/创新"需伴随数值/型号', '防止空洞标题骗取高分'],
        ['专利/产品识别', '"属于专利/论文/产品发布"', '具体正则模式（CNxxxxxx/DOI/项目编号等）', '可程序检测，不依赖语义理解'],
        ['时效性', '硬约束，"无时间→不优先"', '软加分，+0.5，无日期不扣分', '防止结果枯竭；70%+ 页面无日期'],
        ['科普页处理', '硬排除', '降权（排末尾但不丢弃）', '百科类页面仍有信息价值'],
        ['维度间逻辑', '未定义', '加分制叠加，AND→OR', '防止多维条件叠加导致零结果'],
        ['"极度稀缺"判定', '依赖程序判定', '删除，改为不加分不扣分', '此概念无法量化'],
    ],
)

add_separator()

# 页脚
footer = doc.add_paragraph()
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer.add_run('生成时间：2026-06-09').font.size = Pt(9)

footer2 = doc.add_paragraph()
footer2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer2.add_run('对应代码版本：research-agent v2（多维评分系统）').font.size = Pt(9)

# 保存
output_path = 'd:/HuaweiMoveData/Users/HUAWEI/Desktop/暖通智能体/提示词对比与修改说明.docx'
doc.save(output_path)
print(f'DOCX saved to: {output_path}')
