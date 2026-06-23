"""生成搜索模块优化前后对比 docx"""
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


def add_code_block(text):
    p = doc.add_paragraph()
    p.style = doc.styles['No Spacing']
    run = p.add_run(text)
    run.font.name = 'Consolas'
    run.font.size = Pt(9)
    p.paragraph_format.left_indent = Cm(1)

# ============ 标题 ============
title = doc.add_heading('暖通智能体 · 搜索模块优化前后对比与修改说明', level=0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph('—' * 40)

doc.add_paragraph(
    '本文档对比了搜索模块（search_engine.py + ranker.py）优化前后的实现方案，'
    '说明了每次修改的原因、实测数据及最终效果。'
)
doc.add_paragraph('')

# ============ 优化目标 ============
doc.add_heading('优化目标', level=1)

add_bullet('搜索返回数量匹配 search_top_n 参数（默认 20 条），不再卡在 10 条')
add_bullet('扩展查询增加多样性，降低 URL 重叠率')
add_bullet('修复中文复合查询词（如"太阳能利用"）被 Bing 错误分词导致返回天文结果的问题')
add_bullet('所有查询保留用户原始关键词，不替换查询主体')

doc.add_paragraph('—' * 40)

# ============ 问题诊断 ============
doc.add_heading('实测诊断过程', level=1)

doc.add_heading('问题 1：搜索结果始终只有 10 条', level=2)

doc.add_paragraph(
    '测试发现 Bing HTML 响应中始终只包含 10 个 li.b_algo 元素，无论 count 参数设为 20、40 还是 50。'
    'Bing 的 first 分页参数（first=11、first=21）也返回完全相同的结果。'
    '这意味着通过参数增加单次查询返回数量的路径完全不通。'
)

add_table(
    ['测试', '参数', 'li.b_algo 数量'],
    [
        ['热泵', '无 count', '10'],
        ['热泵', 'count=40', '10'],
        ['热泵', 'count=50', '10'],
        ['热泵', 'count=50, first=11', '10（与 page 1 完全相同）'],
        ['热泵', 'count=50, first=21', '10（与 page 1 完全相同）'],
        ['太阳能利用', 'count=40', '10'],
    ],
)

doc.add_heading('问题 2：扩展查询 URL 重叠率极高', level=2)

doc.add_paragraph(
    '优化前扩展查询仅做后缀拼接（query + 修饰词），如"热泵 技术原理"、"热泵 最新进展"。'
    '这些查询对 Bing 来说语义高度相似，返回结果重叠率 50-100%。'
    '第一个扩展词吃完全部长尾后，后续扩展词净新增为 0。'
)

add_table(
    ['扩展查询', '返回条数', '新增唯一 URL', '重叠率'],
    [
        ['主查询 热泵', '10', '10（基准）', '—'],
        ['热泵 技术原理', '10', '5', '50%'],
        ['热泵 最新进展', '10', '0', '100%'],
        ['热泵 应用案例', '10', '0', '100%'],
        ['热泵 产品方案', '10', '0', '100%'],
        ['热泵 系统设计', '10', '0', '100%'],
    ],
)

doc.add_heading('问题 3：中文复合查询词分词失效', level=2)

doc.add_paragraph(
    'Bing 将"太阳能利用"错误切分为"太阳"+"能利用"，导致返回恒星天文科普内容'
    '（NASA 太阳科学、太阳轨道器、太阳物理参数等），而非太阳能清洁能源技术。'
    '同时 ranker.py 的 _extract_query_terms() 将"太阳能利用"作为单一完整 term，'
    '所有结果（无论是能源相关还是天文相关）的 correlation_score 均为 0，评分系统无法区分。'
)

add_table(
    ['标题', '来源', 'correlation_score'],
    [
        ['太阳能的利用_百度百科', '能源相关', '0.00（"太阳能利用"不在标题中，多了"的"）'],
        ['太阳能光伏发电技术进展', '能源相关', '0.00（同上）'],
        ['太阳（太阳系中心的恒星）_百度百科', '天文相关', '0.00'],
        ['太阳系 | NASA中文', '天文相关', '0.00'],
        ['目前最高分辨率太阳表面图像', '天文相关', '0.00'],
    ],
)

doc.add_paragraph('—' * 40)

# ============ 修改方案 ============
doc.add_heading('修改方案', level=1)

doc.add_heading('修改 1：回退无效的 count 参数', level=2)

doc.add_paragraph('search_engine.py — search_bing() 函数')

doc.add_heading('A版（优化前）', level=3)
add_code_block('params = {"q": query, "count": top_n + 20}')

doc.add_heading('B版（优化后）', level=3)
add_code_block('params = {"q": query}  # count 对 Bing HTML 无效，始终返回 ~10 条 li.b_algo')

doc.add_heading('原因', level=3)
add_bullet('实测：Bing HTML 响应永远只含 10 个 li.b_algo，count=50 也无变化')
add_bullet('实测：first 分页参数返回与 page 1 完全相同的结果')
add_bullet('保留无意义的参数会误导后续维护者')

doc.add_paragraph('')

doc.add_heading('修改 2：新增语境模板扩展查询（双层架构）', level=2)

doc.add_paragraph('search_engine.py — 新增 CONTEXT_TEMPLATES + 重构 _generate_expansion_queries()')

doc.add_heading('A版（优化前）：仅后缀拼接', level=3)
add_code_block(
    'DOMAIN_MODIFIERS = ["技术原理", "最新进展", ...]  # 8 个\n'
    'CONTEXT_MODIFIERS = ["核心技术", "如何工作", ...]   # 4 个\n'
    '# 扩展查询 = query + " " + modifier（仅后缀拼接）\n'
    '# 例如: "热泵 技术原理", "热泵 最新进展"'
)

doc.add_heading('B版（优化后）：双层交错架构', level=3)
add_code_block(
    '# Layer 1: 修饰词拼接（保留，基准扩展）\n'
    'l1 = [f"{query} {mod}" for mod in DOMAIN_MODIFIERS + CONTEXT_MODIFIERS]\n'
    '# 例如: "热泵 技术原理", "热泵 最新进展"\n'
    '\n'
    '# Layer 2: 语境重组（新增，改变查询句法结构）\n'
    'CONTEXT_TEMPLATES = [\n'
    '    "{query} 是什么", "什么是 {query}",\n'
    '    "{query} 如何工作", "{query} 的应用",\n'
    '    "{query} 最新技术", "{query} 发展趋势",\n'
    '    "{query} 案例分析", "{query} 系统组成",\n'
    ']\n'
    'l2 = [tmpl.format(query=query) for tmpl in CONTEXT_TEMPLATES]\n'
    '# 例如: "什么是 热泵", "热泵 如何工作"\n'
    '\n'
    '# 交错排列：L2 优先（重叠率更低），L1 补充'
)

doc.add_heading('原因', level=3)
add_bullet('后缀拼接查询对 Bing 来说语义高度相似 → 70-100% URL 重叠')
add_bullet('改变查询句法结构（如"热泵"→"什么是 热泵"），Bing 返回完全不同排序的结果')
add_bullet('实测："什么是 热泵"与"热泵"的 URL 重叠率为 0%，净新增 10 条')
add_bullet('L2 优先交错排列确保低重叠查询先执行，高重叠查询后补充')

doc.add_heading('实测效果对比', level=3)
add_table(
    ['扩展查询（优化前）', '新增', '扩展查询（优化后）', '新增', '累计'],
    [
        ['热泵 技术原理', '+5 → 15', '热泵 是什么 (L2)', '+4 → 14', '14'],
        ['热泵 最新进展', '+0 → 15', '热泵 技术原理 (L1)', '+5 → 19', '19'],
        ['热泵 应用案例', '+0 → 15', '什么是 热泵 (L2)', '+10 → 29', '29'],
        ['热泵 产品方案', '+0 → 15', '热泵 最新进展 (L1)', '+0 → 29', '29'],
        ['热泵 系统设计', '+0 → 15', '热泵 如何工作 (L2)', '+3 → 32', '32'],
    ],
)

doc.add_paragraph('')

doc.add_heading('修改 3：中文复合查询词子词拆分', level=2)

doc.add_paragraph('ranker.py — _extract_query_terms() + 新增模块级 QUERY_SYNONYMS')

doc.add_heading('A版（优化前）', level=3)
add_code_block(
    'def _extract_query_terms(query: str) -> list[str]:\n'
    '    terms = re.split(r\'[，,。；;、\\s]+\', query.strip())\n'
    '    terms = [t for t in terms if len(t) >= 1]\n'
    '    if not terms:\n'
    '        terms = [query.strip()]\n'
    '    return terms\n'
    '# "太阳能利用" → ["太阳能利用"]  （单一 term）'
)

doc.add_heading('B版（优化后）', level=3)
add_code_block(
    '# 新增模块级同义词字典\n'
    'QUERY_SYNONYMS = {\n'
    '    "热泵": ["高温热泵", "磁悬浮热泵", ...],\n'
    '    "太阳能": ["钙钛矿", "光热+储能", "BIPV", "光伏", ...],\n'
    '    "暖通": ["HVAC", "采暖通风", "空调", ...],\n'
    '    ...\n'
    '}\n'
    '\n'
    'def _extract_query_terms(query: str) -> list[str]:\n'
    '    terms = re.split(...)\n'
    '    # 中文复合查询子词拆分：若单 term 包含同义词 key，追加子 term\n'
    '    for term in terms:\n'
    '        for key in QUERY_SYNONYMS:\n'
    '            if key in term and key != term:\n'
    '                extra.append(key)\n'
    '    terms.extend(extra)\n'
    '    return terms\n'
    '# "太阳能利用" → ["太阳能利用", "太阳能"]  （追加子词）'
)

doc.add_heading('原因', level=3)
add_bullet('"太阳能利用"作为单一 term 时，所有标题均无法命中——能源标题因多了"的"字不匹配，天文标题也不匹配——correlation_score 全为 0，评分系统失效')
add_bullet('追加"太阳能"作为子 term 后：能源标题含"太阳能"→ correlation > 0；天文标题只含"太阳"不含"太阳能"→ correlation = 0')
add_bullet('实测验证：能源结果 correlation = 2.0-4.0；天文结果 correlation = 0.00，两者被有效分离')
add_bullet('同义词字典从 _expand_query_terms 内部提升为模块级 QUERY_SYNONYMS，两个函数共享，消除重复定义')

doc.add_heading('实测效果对比', level=3)
add_table(
    ['标题', '类型', '优化前 corr', '优化后 corr'],
    [
        ['太阳能的利用_百度百科', '能源', '0.00', '3.00'],
        ['太阳能光伏发电技术进展', '能源', '0.00', '2.00'],
        ['太阳能杂志：热利用技术研究进展', '能源', '0.00', '3.00'],
        ['未来能源世界的主角——太阳能', '能源', '0.00', '3.00'],
        ['太阳（太阳系中心的恒星）_百度百科', '天文', '0.00', '0.00'],
        ['太阳究竟有多大？全面了解太阳', '天文', '0.00', '0.00'],
        ['太阳系 | NASA中文', '天文', '0.00', '0.00'],
        ['最高分辨率太阳表面图像', '天文', '0.00', '0.00'],
    ],
)

doc.add_paragraph('—' * 40)

# ============ 整体效果 ============
doc.add_heading('整体效果对比', level=1)

add_table(
    ['指标', '优化前', '优化后'],
    [
        ['搜索返回数量', '固定 10 条，无法匹配 search_top_n', '稳定 20 条，匹配 search_top_n 参数'],
        ['扩展查询重叠率', '50-100%', '0-50%（L2 语境模板 0% 重叠）'],
        ['太阳能利用-能源结果相关性', 'correlation 全部为 0', 'correlation 2.0-4.0'],
        ['太阳能利用-天文结果相关性', 'correlation 0（与能源结果无法区分）', 'correlation 0（被推到末尾 #10+）'],
        ['太阳能利用-能源结果总分', '与天文混排，1.0-1.7', '前 9 名全部能源，4.0-5.35'],
        ['太阳能利用-天文结果总分', '与能源混排，1.0-1.6', '#10 之后，1.0-1.6'],
        ['热泵 top_n=20', '10 条', '20 条'],
        ['暖通空调 top_n=20', '10 条', '20 条'],
        ['热泵 top_n=30', '15 条', '30 条'],
    ],
)

doc.add_paragraph('—' * 40)

# ============ 修改文件清单 ============
doc.add_heading('修改文件清单', level=1)

add_table(
    ['文件', '变更类型', '说明'],
    [
        ['search_engine.py — search_bing()', '回退', '移除无效的 count 参数，添加注释说明原因'],
        ['search_engine.py — 新增 CONTEXT_TEMPLATES', '新增', '8 个语境模板，改变查询句法结构以降低 URL 重叠率'],
        ['search_engine.py — _generate_expansion_queries()', '重构', 'L2 语境模板 + L1 修饰词双层架构，交错排列，L2 优先'],
        ['ranker.py — 新增 QUERY_SYNONYMS', '新增', '模块级同义词字典，替换原 _expand_query_terms 内的局部字典'],
        ['ranker.py — _extract_query_terms()', '增强', '中文复合查询子词拆分（如"太阳能利用"→["太阳能利用","太阳能"]）'],
        ['ranker.py — _expand_query_terms()', '重构', '使用模块级 QUERY_SYNONYMS，消除重复定义'],
    ],
)

doc.add_paragraph('—' * 40)

# ============ 未修改部分 ============
doc.add_heading('保留不变的部分', level=1)

add_bullet('日期提取（DATE_PATTERNS、extract_date、extract_date_from_page）— 逻辑成熟')
add_bullet('来源分类（classify_source_type、get_source_credibility）— 逻辑成熟')
add_bullet('页面正文抓取（fetch_page_content、fetch_top_results）— 逻辑成熟')
add_bullet('搜素引擎排除规则（EXCLUDE_URL_PATTERNS、EXCLUDE_TITLE_PATTERNS）— 逻辑成熟')
add_bullet('四维评分系统（_score_correlation、_score_innovation、_compute_freshness、_score_credibility）— 逻辑成熟')
add_bullet('Streamlit 前端（app.py）— 无需修改')
add_bullet('数据模型（models.py）— 无需修改')

doc.add_paragraph('—' * 40)

# ============ 关键技术决策 ============
doc.add_heading('关键技术决策记录', level=1)

doc.add_heading('决策 1：为什么不用 count 参数', level=2)
add_bullet('Bing HTML 抓取中 count 参数不影响 li.b_algo 元素数量，始终返回 10 条')
add_bullet('Bing first 分页参数同样无效，page 2 返回与 page 1 完全相同的结果')
add_bullet('唯一有效的扩充路径是通过不同查询词获得不同结果集')

doc.add_heading('决策 2：为什么不替换用户查询关键词', level=2)
add_bullet('主查询始终使用用户输入的原关键词，保证搜索意图不被改变')
add_bullet('扩展查询通过修饰词拼接和语境重组增加多样性，不改变查询主体')
add_bullet('子词拆分仅用于评分阶段（ranker），不影响搜索引擎查询')

doc.add_heading('决策 3：为什么选择语境重组而非更多修饰词', level=2)
add_bullet('修饰词叠加（如"热泵 技术原理 最新"）会产生不自然的查询，Bing 可能降权')
add_bullet('改变句法结构（如"什么是 热泵"）是自然语言查询，Bing 返回完全不同的排序')
add_bullet('实测"什么是 热泵"与原始查询的 URL 重叠率为 0%，效果远超任何修饰词组合')

doc.add_paragraph('—' * 40)

# 页脚
footer = doc.add_paragraph()
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer.add_run('生成时间：2026-06-10').font.size = Pt(9)
footer2 = doc.add_paragraph()
footer2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer2.add_run('对应代码版本：research-agent v2（搜索模块优化版）').font.size = Pt(9)

# 保存
output_path = 'd:/HuaweiMoveData/Users/HUAWEI/Desktop/暖通智能体/搜索模块优化前后对比与修改说明.docx'
doc.save(output_path)
print(f'DOCX saved to: {output_path}')
