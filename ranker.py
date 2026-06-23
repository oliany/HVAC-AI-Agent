"""结果打分与筛选 —— 多维评分系统

评分模型（加分制叠加，不采用一票否决）：
  1. 基础相关性     max +4.0
  2. 创新性/技术指向 max +2.0
  3. 时效性         max +0.5
  4. 来源可信度     max +2.0
  5. 扩展词辅助     max +0.5
  ─────────────────────────
  理论满分         ~9.0

排除规则（硬排除，不参与排序）：
  - 登录页、注册页、搜索中间页、广告页
  - 导航页、目录页、跳转页、404/403
  - 无标题 / 无摘要

降权规则（保留但排在末尾）：
  - 纯基础科普介绍页（且来源非 gov/edu/研究机构）
"""
import re
from datetime import date
from models import SearchResult
from search_engine import get_source_credibility

# ======================== 硬排除规则 ========================

EXCLUDE_URL_PATTERNS = [
    r"/login", r"/signin", r"/auth", r"/register", r"/account",
    r"/user/", r"/search\?", r"/search/", r"/find\?", r"/s\?",
    r"bing\.com/search", r"google\.com/search", r"baidu\.com/s\?",
    r"duckduckgo\.com", r"/redirect", r"/jump", r"/go\?url=",
    r"/ad/", r"/ads/", r"doubleclick", r"advertisement",
]

EXCLUDE_TITLE_PATTERNS = [
    r"^(登录|注册|签到|Login|Sign In|SignIn|Register|Log In)",
    r"^(首页|主页|Home\s*Page|Index)",
    r"^(导航|目录|站点地图|Sitemap|Site Map)",
    r"^(搜索结果|Search Results|SearchResult)",
    r"^(404|403|500)",
    r"^跳转", r"^Redirect", r"^验证",
    r"^(广告|Ad\b|Advertisement)",
    r"^(API|接口文档|开发者文档)",
]

# ======================== 降权规则 ========================

# 纯基础科普 → 降权（不排除）
SCIENCE_TITLE_PATTERNS = [
    r"什么是", r"基础知识", r"入门", r"科普",
    r"基本概念", r"定义", r"简介",
]
SCIENCE_EXEMPT_SOURCES = {"gov", "edu", "research"}

# ======================== 创新性/技术指向关键词 ========================

# 强指向词 —— 单独命中即满足
INNOVATION_HARD = [
    "新型", "首台", "首次", "下一代",
    "示范工程", "示范项目", "验收通过", "验收",
]

# 条件指向词 —— 需伴随数值/型号/具体信息才计入
INNOVATION_CONDITIONAL = ["突破", "升级", "创新"]

# 技术规格伴随模式（验证条件指向词的有效性）
SPEC_ACCOMPANIMENT = [
    re.compile(r'\d+\s*[WwKk]', re.I),       # 10kW, 500W
    re.compile(r'\d+\s*[℃°]'),               # 80℃
    re.compile(r'\d+\.?\d*\s*[%％]'),         # 30%
    re.compile(r'[A-Z]{2,}[-\s]?\d+'),        # COP5, R410A
    re.compile(r'\d+\s*[吨级台套个条]'),       # 100台, 5套
    re.compile(r'型号[：:]\s*\w+'),           # 型号：XXX
    re.compile(r'\d+[年]'),                   # 2024年
]

# 专利/论文/产品硬标识
PATENT_HARD_INDICATORS = [
    re.compile(r'专利[号编]', re.I),
    re.compile(r'发明专利'),
    re.compile(r'实用新型'),
    re.compile(r'CN\d{8,}[A-Z]?'),
    re.compile(r'DOI[:\s]?\s*10\.'),
    re.compile(r'项目编号[：:]\s*\w+'),
    re.compile(r'验收报告'),
    re.compile(r'产品发布[会]?'),
    re.compile(r'示范工程'),
]

# 通用技术形容词 —— 单独不满足创新性（仅微量加分）
GENERIC_TECH_WORDS = ["高效", "智能", "先进", "优化", "新一代"]

# ======================== 日期提取与时效性 ========================

def _parse_date(date_str: str):
    """解析日期字符串为 date 对象"""
    if not date_str:
        return None
    try:
        parts = date_str.split("-")
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except (ValueError, IndexError):
        return None


def _compute_freshness(extracted_date: str) -> tuple[float, str]:
    """根据提取的日期计算时效性加分（渐进式，当前年份最高）"""
    import sys
    if not extracted_date:
        print(f"[_compute_freshness] 无日期 → 0.0", file=sys.stderr, flush=True)
        return 0.0, "无日期"
    d = _parse_date(extracted_date)
    if d is None:
        print(f"[_compute_freshness] 日期解析失败: '{extracted_date}' → 0.0", file=sys.stderr, flush=True)
        return 0.0, "日期解析失败"
    today = date.today()
    current_year = today.year
    if d.year == current_year:
        score, label = 0.5, f"今年 ({extracted_date})"
    elif d.year == current_year - 1:
        score, label = 0.4, f"去年 ({extracted_date})"
    elif d.year == current_year - 2:
        score, label = 0.3, f"前年 ({extracted_date})"
    elif current_year - 6 <= d.year <= current_year - 3:
        score, label = 0.2, f"{d.year}年"
    else:
        score, label = 0.0, f"较早 ({extracted_date})"
    print(f"[_compute_freshness] date={extracted_date} year={d.year} current_year={current_year} → {score} ({label})", file=sys.stderr, flush=True)
    return score, label


# ======================== 排查函数 ========================

def _is_excluded(result: SearchResult) -> tuple[bool, str]:
    """判断结果是否应被硬排除"""
    url_lower = result.url.lower()
    title = result.title

    for pat in EXCLUDE_URL_PATTERNS:
        if re.search(pat, url_lower):
            return True, f"URL 命中排除规则: {pat}"

    for pat in EXCLUDE_TITLE_PATTERNS:
        if re.search(pat, title, re.IGNORECASE):
            return True, f"标题命中排除规则: {pat}"

    if not title.strip():
        return True, "标题为空"
    if not result.snippet.strip():
        return True, "摘要为空"

    if re.search(r"/(category|tag|topic|archives?|list|index|default)\.?(html|php|aspx?|jsp)?$", url_lower):
        return True, "疑似导航/目录页"

    return False, ""


def _should_deprioritize(result: SearchResult) -> tuple[bool, str]:
    """判断是否应降权（非排除）"""
    title = result.title
    for pat in SCIENCE_TITLE_PATTERNS:
        if pat in title:
            if result.source_type not in SCIENCE_EXEMPT_SOURCES:
                return True, f"纯基础科普页（标题含「{pat}」且来源非权威机构）"
    return False, ""


# ======================== 分维评分 ========================

def _score_correlation(result: SearchResult, query: str, query_terms: list[str]) -> float:
    """维度1：基础相关性 (max ~4.0)"""
    score = 0.0
    title_lower = result.title.lower()
    snippet_lower = result.snippet.lower()
    body_lower = result.body_content.lower() if result.body_content else ""
    query_lower = query.lower().strip()

    # 完整 query 命中标题
    if query_lower in title_lower:
        score += 3.0
    else:
        term_hits_title = sum(1 for t in query_terms if t.lower() in title_lower)
        score += term_hits_title * 2.0

    # Snippet 命中
    term_hits_snippet = sum(1 for t in query_terms if t.lower() in snippet_lower)
    score += term_hits_snippet * 1.0

    # 正文命中
    if body_lower:
        term_hits_body = sum(1 for t in query_terms if t.lower() in body_lower)
        score += term_hits_body * 0.5

    return min(score, 4.0)


def _check_spec_accompaniment(text: str) -> bool:
    """检查文本中是否包含技术规格/数值/型号"""
    for pat in SPEC_ACCOMPANIMENT:
        if pat.search(text):
            return True
    return False


def _score_innovation(result: SearchResult) -> tuple[float, str]:
    """维度2：创新性/产品技术指向 (max +2.0)"""
    score = 0.0
    reasons = []
    combined = f"{result.title} {result.snippet} {result.body_content[:2000] if result.body_content else ''}"

    # 2a. 强指向词命中
    hard_hits = [w for w in INNOVATION_HARD if w in combined]
    if hard_hits:
        bonus = min(len(hard_hits) * 0.4, 1.2)
        score += bonus
        reasons.append(f"创新强指向: {', '.join(hard_hits[:3])}")

    # 2b. 条件指向词 + 伴随验证
    cond_hits = [w for w in INNOVATION_CONDITIONAL if w in combined]
    if cond_hits and _check_spec_accompaniment(combined):
        bonus = min(len(cond_hits) * 0.3, 0.8)
        score += bonus
        reasons.append(f"创新条件指向(已验证): {', '.join(cond_hits[:3])}")
    elif cond_hits:
        # 有条件词但无伴随 → 微量分
        score += 0.15
        reasons.append(f"创新条件指向(弱): {', '.join(cond_hits[:2])}")

    # 2c. 专利/论文/产品硬标识
    patent_hits = []
    for pat in PATENT_HARD_INDICATORS:
        if pat.search(combined):
            patent_hits.append(pat.pattern[:15])
    if patent_hits:
        bonus = min(len(patent_hits) * 0.3, 0.8)
        score += bonus
        reasons.append(f"专利/产品标识: {', '.join(patent_hits[:3])}")

    # 2d. 通用技术词 → 微量加分（单独不满足创新性）
    generic_hits = [w for w in GENERIC_TECH_WORDS if w in combined]
    if generic_hits:
        score += 0.1
        if not reasons:  # 只有通用词没有强指向
            reasons.append("仅通用技术词")

    return min(score, 2.0), "; ".join(reasons) if reasons else ""


def _score_credibility(source_type: str) -> float:
    """维度4：来源可信度 (max +2.0)"""
    credibility = get_source_credibility(source_type)
    return credibility * 2.0


# ======================== 查询词扩展同义词 ========================

QUERY_SYNONYMS = {
    "热泵": ["高温热泵", "磁悬浮热泵", "CO₂热泵", "空气源热泵", "地源热泵", "水源热泵"],
    "太阳能": ["钙钛矿", "光热+储能", "BIPV", "光伏", "太阳能发电", "太阳能热水"],
    "暖通": ["HVAC", "采暖通风", "空调", "供热", "通风"],
    "空调": ["制冷", "air condition", "HVAC", "冷水机组"],
    "节能": ["能耗", "能效", "节能技术", "绿色建筑"],
}

# ======================== 辅助函数 ========================

def _extract_query_terms(query: str) -> list[str]:
    """从 query 中提取关键词，含中文复合词子词拆分"""
    terms = re.split(r'[，,。；;、\s]+', query.strip())
    terms = [t for t in terms if len(t) >= 1]
    if not terms:
        terms = [query.strip()]
    # 中文复合查询：若单 term 包含同义词词典 key，追加子 term
    # 例如 "太阳能利用" → 追加 "太阳能"，使相关结果能命中而天文结果不能
    extra = []
    for term in terms:
        for key in QUERY_SYNONYMS:
            if key in term and key != term:
                extra.append(key)
    terms.extend(extra)
    return terms


def _expand_query_terms(query: str, query_terms: list[str]) -> list[str]:
    """生成 query 扩展词用于辅助匹配（不替代原始 query）"""
    expanded = list(query_terms)
    for term in query_terms:
        if term in QUERY_SYNONYMS:
            expanded.extend(QUERY_SYNONYMS[term])
    return expanded


# ======================== 主入口 ========================

def rank_and_filter(
    results: list[SearchResult],
    query: str,
) -> tuple[list[SearchResult], dict]:
    """
    对搜索结果做四维评分 + 排除 + 降权 + 排序。
    返回 (排序后的结果列表, 统计信息)
    """
    query_terms = _extract_query_terms(query)
    expanded_terms = _expand_query_terms(query, query_terms)

    stats = {
        "total_input": len(results),
        "excluded": 0,
        "excluded_reasons": [],
        "deprioritized": 0,
        "deprioritized_reasons": [],
        "retained": 0,
        "keyword_hits": {},
        "innovation_count": 0,
        "freshness_count": 0,
        "ranking_basis": "基础相关性(4)+创新性(2)+时效性(0.5)+来源可信度(2)+扩展词辅助(0.5)",
    }

    # 统计关键词命中
    for term in query_terms:
        hits = sum(1 for r in results
                   if term.lower() in r.title.lower()
                   or term.lower() in r.snippet.lower())
        stats["keyword_hits"][term] = hits

    # 处理每条结果
    scored_results = []
    for r in results:
        # 1. 硬排除检查
        excluded, reason = _is_excluded(r)
        if excluded:
            stats["excluded"] += 1
            stats["excluded_reasons"].append({"title": r.title[:40], "reason": reason})
            continue

        # 2. 多维评分（加分制叠加）
        r.correlation_score = round(_score_correlation(r, query, query_terms), 2)
        r.innovation_score, innovation_reason = _score_innovation(r)
        r.freshness_score, freshness_label = _compute_freshness(r.extracted_date)
        r.credibility_score = round(_score_credibility(r.source_type), 2)

        # 3. 扩展词小幅加分
        expansion_bonus = 0.0
        for term in expanded_terms:
            if term not in query_terms:
                if term.lower() in r.title.lower():
                    expansion_bonus += 0.3
                if term.lower() in r.snippet.lower():
                    expansion_bonus += 0.15
        expansion_bonus = min(expansion_bonus, 0.5)

        r.relevance_score = round(
            r.correlation_score
            + r.innovation_score
            + r.freshness_score
            + r.credibility_score
            + expansion_bonus,
            2,
        )

        # 4. 降权检查
        should_dep, dep_reason = _should_deprioritize(r)
        r.deprioritized = should_dep
        r.deprioritized_reason = dep_reason if should_dep else ""
        if should_dep:
            stats["deprioritized"] += 1
            stats["deprioritized_reasons"].append({"title": r.title[:40], "reason": dep_reason})

        if r.innovation_score > 0:
            stats["innovation_count"] += 1
        if r.freshness_score > 0:
            stats["freshness_count"] += 1

        scored_results.append(r)

    # 排序：降权结果排在后面，同等降权按分数
    scored_results.sort(key=lambda r: (r.deprioritized, -r.relevance_score))

    # 分配排位
    for i, r in enumerate(scored_results):
        r.rank_position = i + 1

    stats["retained"] = len(scored_results)

    return scored_results, stats
