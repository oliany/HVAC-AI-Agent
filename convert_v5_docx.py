"""生成第五节提示词对比 docx"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

doc = Document()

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
    bq = doc.add_paragraph()
    bq.style = doc.styles['Intense Quote']
    bq.text = text


def add_bullet(text):
    return doc.add_paragraph(text, style='List Bullet')


def add_table(headers, data):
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


# ============ 标题 ============
title = doc.add_heading('暖通智能体 · 第五节「总结小报要求」提示词对比与修改说明', level=0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph('—' * 40)

doc.add_paragraph(
    '本文档对比了用户输入的优化版提示词（A版）与经可行性诊断后给出的可执行修改版（B版），'
    '并说明了每次修改的原因。B版已通过代码实现验证。'
)
doc.add_paragraph('')
doc.add_paragraph(
    '核心变更：B版明确区分了"LLM 模式"和"提取式回退模式"，'
    '将A版中依赖语义理解的不可执行要求改为在 LLM 模式下可执行、'
    '在提取式模式下诚实降级的表述。'
)
doc.add_paragraph('—' * 40)

# ============ 原版 v5 完整提示词 ============
doc.add_heading('A版（用户输入的优化版）', level=1)
add_quote(
    '五、总结小报要求\n'
    '必须生成一个聚焦近三年创新技术与产品的总结小报，结构如下：\n'
    '1. 查询主题：用户输入的细分领域 + 时间范围（近三年）\n'
    '2. 采样与检索概况：总搜索结果数/通过筛选数/实际采样数、'
    '采样方法（分层/随机）及各层命中情况\n'
    '3. 创新技术与产品清单（核心部分）：以列表或表格形式列出至少3项不同技术或产品，'
    '每项包括：技术/产品名称、创新点（30字以内）、来源（机构/公司+时间）、'
    '关键性能/参数（如有）\n'
    '4. 技术与产品对比分析（可选但推荐）：对上述清单中的2-3项进行比较，'
    '如能效、适用场景、成熟度等\n'
    '5. 重要来源链接：列出3-5个原始信息源的URL\n'
    '6. 当前结论：该细分领域近三年创新活跃度、主流技术方向、最具潜力的产品\n'
    '7. 不确定点与信息缺口：未覆盖的技术路线、缺少测试数据的产品等\n'
    '8. 后续检索建议：建议补充的关键词或数据源\n'
    '格式要求：小报必须可直接在前端展示，禁止纯段落堆积，'
    '应使用标题、列表、表格等结构化元素'
)
doc.add_paragraph('—' * 40)

# ============ 逐条诊断 ============
doc.add_heading('逐条可行性诊断', level=1)

# --- 条款 3 ---
doc.add_heading('条款 3：创新技术与产品清单（⚠️ 最严重的不匹配）', level=2)

doc.add_heading('A版原文', level=3)
add_quote(
    '以列表或表格形式列出至少3项不同技术或产品，每项包括：'
    '技术/产品名称、创新点（30字以内）、来源（机构/公司+时间）、关键性能/参数（如有）'
)

doc.add_heading('诊断结论', level=3)

add_bullet(
    '技术/产品名称抽取 = NER 任务：程序看到一段话，要从中识别"什么是产品名、'
    '什么是修饰语、什么是背景描述"——这是命名实体识别，当前提取式系统不做 NER。'
)
add_bullet(
    '创新点（30字以内）= 抽象式摘要：从技术段落中提炼差异点并压缩到30字，'
    '这需要语义理解和重写能力，提取式系统无法完成。'
)
add_bullet(
    '至少3项 = 不可控的数量硬约束：对于宽泛查询（如"热泵"），搜索结果可能不包含3个'
    '不同的具名产品。硬性要求3项会导致在信息不足时被迫编造。'
)

doc.add_heading('关键问题', level=3)
p = doc.add_paragraph()
run = p.add_run(
    '这三个子要求在纯规则系统中均不可执行。'
    '要实现，必须接入 LLM 进行语义理解与信息抽取。'
)
run.font.color.rgb = RGBColor(0xC0, 0x39, 0x2B)

doc.add_heading('B版修改', level=3)
add_quote(
    '3. 创新技术与产品清单（LLM 模式）/ 核心发现列表（提取式回退模式）\n\n'
    'LLM 模式：以表格形式列出搜索结果中实际出现的技术或产品，每项包括：\n'
    '- 技术/产品名称\n'
    '- 创新点（30字以内，LLM 根据上下文提炼）\n'
    '- 来源机构/公司 + 时间（如可提取）\n'
    '- 关键性能/参数（如 COP值、功率、效率等，无可标注"—"）\n'
    '不硬性要求 ≥3 项，以搜索结果中实际检出量为准。\n\n'
    '提取式回退模式：以编号列表展示核心发现句子，不尝试结构化为技术条目。'
)

doc.add_paragraph('—' * 40)

# --- 条款 4 ---
doc.add_heading('条款 4：技术与产品对比分析', level=2)

doc.add_heading('A版原文', level=3)
add_quote('对上述清单中的2-3项进行比较，如能效、适用场景、成熟度等')

doc.add_heading('诊断结论', level=3)
add_bullet(
    '比较分析需要跨条目推理。系统能提取 A 的 COP=4.5、B 的 COP=3.8，'
    '但不会推理"因此 A 更高效"——这是语义推理。'
)
add_bullet(
    '"适用场景""成熟度"是抽象概念，无法通过关键词匹配可靠分类。'
)

doc.add_heading('B版修改', level=3)
add_quote(
    '4. 技术与产品对比分析（LLM 模式，可选）/ 提取式模式下不输出此项\n\n'
    'LLM 模式：若搜索内容覆盖了多个可比较的技术方案，LLM 可输出 2-3 个维度的对比'
    '（如能效、适用场景、成熟度）。若信息不足以对比，则标注'
    '"搜索结果中可对比的信息不足"。\n\n'
    '提取式回退模式：不输出此项。系统不做不可靠的伪比较。'
)

doc.add_paragraph('—' * 40)

# --- 条款 6 ---
doc.add_heading('条款 6：当前结论', level=2)

doc.add_heading('A版原文', level=3)
add_quote('该细分领域近三年创新活跃度、主流技术方向、最具潜力的产品')

doc.add_heading('诊断结论', level=3)
add_bullet('"创新活跃度""主流技术方向""最具潜力"都是分析性判断，需领域知识和推理能力。')
add_bullet('提取式系统只能做词频统计，无法从高频词中归纳"方向"或判断"潜力"。')

doc.add_heading('B版修改', level=3)
add_quote(
    '6. 当前结论（LLM 模式包含分析性判断，提取式模式仅陈述统计事实）\n\n'
    'LLM 模式：基于搜索结果，LLM 可归纳该领域近三年的创新活跃度总体印象、'
    '主要技术方向、值得关注的方向（需标明"基于本次搜索结果，非全面调研"）。\n\n'
    '提取式回退模式：客观陈述——高频关键词（前5个）、'
    '含创新信号的结果数及占比、来源类型分布。不输出主观判断。'
)

doc.add_paragraph('—' * 40)

# --- 条款 7 ---
doc.add_heading('条款 7：不确定点与信息缺口', level=2)

doc.add_heading('A版原文', level=3)
add_quote('未覆盖的技术路线、缺少测试数据的产品等')

doc.add_heading('诊断结论', level=3)
add_bullet(
    '识别"未覆盖的技术路线"需要知道该领域存在哪些技术路线。'
    '系统没有暖通领域知识图谱，无法判断哪些路线缺失了。'
)
add_bullet('"缺少测试数据"同样需要知道哪些数据是"应该有但没找到"的。')

doc.add_heading('B版修改', level=3)
add_quote(
    '7. 不确定点与信息缺口\n\n'
    'LLM 模式：LLM 可结合自身领域知识，指出本次搜索结果中未覆盖或覆盖不足的'
    '技术方向/数据类型（需注明"基于模型先验知识，非搜索结果直接推断"）。\n\n'
    '提取式回退模式：仅报告可观测的事实——成功读取正文的页面比例、'
    '可确认时效性（≥2024）的结果占比、搜索结果中是否缺少某类来源'
    '（如无学术论文、无政府文件）、扩展词命中率（低命中率可能暗示信息缺口）。'
)

doc.add_paragraph('—' * 40)

# --- 条款 2 ---
doc.add_heading('条款 2：采样与检索概况', level=2)

doc.add_heading('A版原文', level=3)
add_quote('采样方法（分层/随机）及各层命中情况')

doc.add_heading('诊断结论', level=3)
add_bullet('当前系统不是采样系统。实际流程是"搜索引擎返回 top-N → 相关性排序 → 取前K条"。')
add_bullet('没有分层设计，没有随机采样。标注"分层/随机"会误导用户以为系统具备此能力。')

doc.add_heading('B版修改', level=3)
add_quote(
    '2. 检索概况：\n'
    '- 搜索引擎返回原始结果数 / 经排除过滤后保留数 / 实际抓取正文数\n'
    '- 结果来源类型分布（政府/教育/研究/企业/新闻等各多少条）\n'
    '- 含创新信号的结果数 / 可确认 ≥2024 的结果数\n'
    '当前采用"搜索引擎返回 → 相关性排序 → 取前K条"的检索策略。'
    '未使用分层采样。'
)

doc.add_paragraph('—' * 40)

# ============ 完整 B版提示词 ============
doc.add_heading('B版（可执行修改版）完整提示词', level=1)

p = doc.add_paragraph()
run = p.add_run('五、总结小报要求')
run.bold = True
doc.add_paragraph('')

doc.add_paragraph(
    '系统优先使用 LLM 生成结构化小报；若 LLM 不可用（未配置 API Key 或调用失败），'
    '自动回退到提取式摘要模式。以下标注了两种模式的输出差异。'
)
doc.add_paragraph('')

# 1
p = doc.add_paragraph()
p.add_run('1. 查询主题').bold = True
doc.add_paragraph('用户输入的细分领域。LLM 模式下附带时间范围（近三年 2024-2026）。')

# 2
p = doc.add_paragraph()
p.add_run('2. 检索概况').bold = True
doc.add_paragraph('两种模式均展示：')
add_bullet('搜索引擎返回原始结果数 / 经排除规则过滤后保留数 / 实际抓取正文数')
add_bullet('结果来源类型分布（分类型计数）、含创新信号的结果数、可确认时效的结果数')
add_bullet('检索策略说明："搜索引擎返回 → 相关性排序 → 取前K条"（未使用分层采样）')

# 3
p = doc.add_paragraph()
p.add_run('3. 创新技术与产品清单 / 核心发现列表').bold = True
doc.add_paragraph('LLM 模式：')
add_bullet('以表格形式列出搜索结果中实际出现的技术/产品')
add_bullet('每项包含：名称、创新点（≤30字）、来源（机构+时间）、关键性能/参数')
add_bullet('以实际检出量为准，不硬性要求 ≥3 项')
doc.add_paragraph('提取式回退模式：')
add_bullet('以编号列表展示核心发现句子（基于词频和位置评分提取）')
add_bullet('不尝试结构化为技术条目')

# 4
p = doc.add_paragraph()
p.add_run('4. 技术与产品对比分析').bold = True
doc.add_paragraph('LLM 模式（可选）：')
add_bullet('若内容覆盖多个可比较方案，LLM 输出 2-3 个维度的对比')
add_bullet('信息不足时标注"搜索结果中可对比的信息不足"')
doc.add_paragraph('提取式回退模式：不输出此项。')

# 5
p = doc.add_paragraph()
p.add_run('5. 重要来源链接').bold = True
doc.add_paragraph('两种模式均：列出 3-5 个原始信息源的 URL、标题、域名、相关性分数。')

# 6
p = doc.add_paragraph()
p.add_run('6. 当前结论').bold = True
doc.add_paragraph('LLM 模式：归纳创新活跃度、技术方向、有潜力的方向（需注明范围限定）。')
doc.add_paragraph('提取式回退模式：陈述可统计事实——高频词、创新信号占比、来源分布。')

# 7
p = doc.add_paragraph()
p.add_run('7. 不确定点与信息缺口').bold = True
doc.add_paragraph('LLM 模式：结合领域知识指出未覆盖的技术方向或缺失的数据类型。')
doc.add_paragraph(
    '提取式回退模式：报告可观测事实——正文成功率、时效性占比、来源类型缺失情况、'
    '扩展词命中率。'
)

# 8
p = doc.add_paragraph()
p.add_run('8. 后续检索建议').bold = True
doc.add_paragraph('LLM 模式：给出具体的关键词和数据源建议。')
doc.add_paragraph('提取式回退模式：给出通用建议 + 扩展词命中率低的提示。')

# 格式要求
p = doc.add_paragraph()
p.add_run('格式要求').bold = True
doc.add_paragraph('两种模式均：使用标题、列表、表格等结构化元素。前端（Streamlit）天然支持。')

doc.add_paragraph('—' * 40)

# ============ 修改要点对照表 ============
doc.add_heading('修改要点对照表', level=1)

add_table(
    ['条款', 'A版要求', 'B版改动', '原因'],
    [
        ['3. 技术清单',
         '必须 ≥3 项，含创新点30字、来源机构+时间',
         '区分 LLM/提取式两种模式；不硬性要求≥3项；提取式模式不尝试结构化',
         'NER + 抽象摘要需 LLM；提取式无法可靠抽取实体和压缩创新点'],
        ['4. 对比分析',
         '对2-3项进行能效/场景/成熟度比较',
         'LLM模式可选输出；提取式模式不输出此项',
         '跨条目比较推理需 LLM；提取式做不出有意义的比较'],
        ['6. 结论',
         '创新活跃度、主流方向、最具潜力产品（分析性判断）',
         'LLM模式保留分析性判断（注明限定）；提取式仅陈述统计事实',
         '"最具潜力"等判断超出规则系统能力范围'],
        ['7. 不确定点',
         '未覆盖的技术路线、缺少测试数据的产品（需领域知识）',
         'LLM模式利用模型先验知识指出缺口；提取式仅报告可观测指标',
         '识别"缺失的技术路线"需领域知识图谱，系统不具备'],
        ['2. 采样方法',
         '分层/随机采样',
         '如实说明当前策略（top-N→排序→前K条），不声称分层采样',
         '当前系统未实现分层采样，标注会误导用户'],
        ['整体架构',
         '不区分生成方式，所有要求同等适用',
         '明确区分 LLM 模式 / 提取式回退模式，每项标注两种模式下的行为差异',
         '确保无论是否配置 LLM，系统输出均诚实反映实际能力'],
    ],
)

doc.add_paragraph('—' * 40)

# ============ 技术实现说明 ============
doc.add_heading('配套代码变更', level=1)

add_table(
    ['文件', '变更类型', '说明'],
    [
        ['models.py', '扩展', '新增 TechItem、ComparisonItem 数据类；SummaryReport 增加 tech_items/comparison/generated_by/llm_model/llm_error 字段'],
        ['config.py', '新增', 'LLM 配置模块，支持 OpenAI 兼容接口（DeepSeek/Qwen/Ollama 等），环境变量 + 运行时覆盖'],
        ['summarizer.py', '重写', 'LLM 结构化生成（SYSTEM_PROMPT + JSON Schema）+ 提取式回退；_call_llm() 调用 OpenAI SDK；_parse_llm_json() 解析结构化输出'],
        ['app.py', '更新', '侧边栏 LLM 配置面板（API Key / Base URL / Model）；小报区按 LLM/提取式模式切换展示逻辑；tech_items 表格渲染'],
        ['requirements.txt', '更新', '新增 openai>=1.0.0'],
    ],
)

doc.add_paragraph('')
doc.add_paragraph(
    'LLM 支持任意 OpenAI 兼容接口，推荐配置示例：\n'
    '- OpenAI: Base URL = https://api.openai.com/v1, Model = gpt-4o-mini\n'
    '- DeepSeek: Base URL = https://api.deepseek.com/v1, Model = deepseek-chat\n'
    '- 阿里 Qwen: Base URL = https://dashscope.aliyuncs.com/compatible-mode/v1, Model = qwen-turbo\n'
    '- 本地 Ollama: Base URL = http://localhost:11434/v1, Model = llama3'
)

doc.add_paragraph('—' * 40)

# 页脚
footer = doc.add_paragraph()
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer.add_run('生成时间：2026-06-09').font.size = Pt(9)
footer2 = doc.add_paragraph()
footer2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer2.add_run('对应代码版本：research-agent v2（LLM 增强版）').font.size = Pt(9)

# 保存
output_path = 'd:/HuaweiMoveData/Users/HUAWEI/Desktop/暖通智能体/第五节提示词对比与修改说明.docx'
doc.save(output_path)
print(f'DOCX saved to: {output_path}')
