"""搜索引擎调用与结果解析 —— 真实联网搜索"""
import re
import time
from datetime import date
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from models import SearchResult

# ======================== 请求配置 ========================

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

REQUEST_TIMEOUT = 15
MAX_RETRIES = 1

# ======================== 日期提取 ========================

DATE_PATTERNS = [
    # meta 标签（英文/标准）
    re.compile(r'<meta[^>]+name=["\'](?:pubdate|publisheddate|publish_date|date|createdate|release_date)["\'][^>]+content=["\'](\d{4}-\d{2}-\d{2})', re.I),
    re.compile(r'<meta[^>]+property=["\']article:published_time["\'][^>]+content=["\'](\d{4}-\d{2}-\d{2})', re.I),
    # 中文页面常见格式：发布时间：2024-06-10 / 发布日期：2024年6月10日
    re.compile(r'(?:发布|发表|创建|更新|修改|上传)日期?[：:]\s*(\d{4})[/年.-](\d{1,2})[/月.-](\d{1,2})[日号]?'),
    re.compile(r'(?:发布|发表|创建|更新|修改|上传)时间[：:]\s*(\d{4})[/年.-](\d{1,2})[/月.-](\d{1,2})[日号]?'),
    re.compile(r'日期?[：:]\s*(\d{4})[/年.-](\d{1,2})[/月.-](\d{1,2})[日号]?'),
    re.compile(r'时间[：:]\s*(\d{4})[/年.-](\d{1,2})[/月.-](\d{1,2})[日号]?'),
    # 通用中文日期：2024年6月10日 / 2024年06月10日
    re.compile(r'(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日'),
    re.compile(r'(\d{4})\s*[年/.-]\s*(\d{1,2})\s*[月/.-]\s*(\d{1,2})\s*日?'),
    re.compile(r'(\d{4})\s*[年/.-]\s*(\d{1,2})\s*月?'),
    # ISO & 紧凑格式
    re.compile(r'(\d{4})-(\d{2})-(\d{2})'),
    re.compile(r'(\d{4})(\d{2})(\d{2})'),
]

# URL 路径中的日期
URL_DATE_PATTERNS = [
    re.compile(r'/(\d{4})/(\d{2})/(\d{2})[/._-]'),
    re.compile(r'/(\d{4})(\d{2})(\d{2})[/._-]'),
    re.compile(r'/(\d{4})-(\d{2})-(\d{2})[/._-]'),
]


def _parse_date_match(match) -> str:
    groups = match.groups()
    try:
        y = int(groups[0])
        m = int(groups[1]) if len(groups) > 1 else 1
        d = int(groups[2]) if len(groups) > 2 else 1
        if not (1900 <= y <= 2100):
            return ""
        if not (1 <= m <= 12):
            m = 1
        if not (1 <= d <= 31):
            d = 1
        return f"{y:04d}-{m:02d}-{d:02d}"
    except (ValueError, IndexError):
        return ""


def extract_date(text: str) -> str:
    if not text:
        return ""
    for pattern in DATE_PATTERNS:
        match = pattern.search(text)
        if match:
            result = _parse_date_match(match)
            if result and "2015-01-01" <= result <= "2030-12-31":
                return result
    return ""


def extract_date_from_url(url: str) -> str:
    """从 URL 路径中提取日期"""
    if not url:
        return ""
    for pattern in URL_DATE_PATTERNS:
        match = pattern.search(url)
        if match:
            result = _parse_date_match(match)
            if result and "2015-01-01" <= result <= "2030-12-31":
                return result
    return ""


def extract_date_from_page(html: str, title: str, snippet: str, url: str = "") -> str:
    """从多个来源提取日期：HTML meta → 页面文本 → 标题 → 摘要 → URL"""
    d = extract_date(html[:8000])
    if d:
        return d
    d = extract_date(title)
    if d:
        return d
    d = extract_date(snippet)
    if d:
        return d
    return extract_date_from_url(url)


# ======================== 来源分类 ========================

SOURCE_CREDIBILITY = {
    "gov": 0.90, "edu": 0.85, "research": 0.80,
    "org": 0.70, "industry": 0.65, "news": 0.60, "general": 0.50,
}

GOV_DOMAINS = {".gov.cn", ".gov", ".gov.hk", ".gov.mo"}
EDU_DOMAINS = {".edu.cn", ".edu", ".edu.hk", ".ac.cn", ".ac.uk", ".ac.jp"}
RESEARCH_DOMAINS = {".cas.cn", ".caas.cn", ".cafs.ac.cn", "researchgate.net", "scholar"}
ORG_DOMAINS = {".org.cn", ".org", ".ngo"}
NEWS_KEYWORDS = [
    "news", "xinhua", "people", "gmw", "chinanews", "cctv",
    "sina", "sohu", "163", "qq", "ifeng", "thepaper",
    "huanqiu", "yicai", "caixin", "ftchinese", "bjnews",
    "cri", "china", "cntv", "tianya",
]


def classify_source_type(domain: str) -> str:
    domain_lower = domain.lower()
    for d in GOV_DOMAINS:
        if domain_lower.endswith(d):
            return "gov"
    for d in EDU_DOMAINS:
        if domain_lower.endswith(d):
            return "edu"
    for d in RESEARCH_DOMAINS:
        if d in domain_lower:
            return "research"
    for d in ORG_DOMAINS:
        if domain_lower.endswith(d):
            return "org"
    for kw in NEWS_KEYWORDS:
        if kw in domain_lower:
            return "news"
    return "general"


def get_source_credibility(source_type: str) -> float:
    return SOURCE_CREDIBILITY.get(source_type, 0.50)


# ======================== Bing 搜索 ========================

BING_URL = "https://www.bing.com/search"


def _parse_bing_results(html: str, top_n: int) -> list[SearchResult]:
    """解析 Bing HTML 页面中的搜索结果"""
    soup = BeautifulSoup(html, "html.parser")
    elements = soup.select("li.b_algo")
    results = []
    for el in elements:
        if len(results) >= top_n:
            break
        link_el = el.select_one("h2 a")
        snippet_el = el.select_one(".b_caption p")
        if not link_el:
            continue
        title = link_el.get_text(strip=True)
        href = link_el.get("href", "")
        snippet = snippet_el.get_text(strip=True) if snippet_el else ""
        try:
            domain = urlparse(href).netloc
        except Exception:
            domain = "unknown"
        source_type = classify_source_type(domain)
        results.append(SearchResult(
            title=title, url=href, domain=domain,
            snippet=snippet, source_type=source_type,
        ))
    return results


def search_bing(query: str, top_n: int = 20) -> tuple[list[SearchResult], str]:
    """Bing 搜索，count 参数对 HTML 响应无效(Bing 始终返回~10条 li.b_algo)，失败自动重试一次"""
    params = {"q": query}
    last_error = ""
    for attempt in range(MAX_RETRIES + 1):
        try:
            resp = requests.get(BING_URL, params=params, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            results = _parse_bing_results(resp.text, top_n)
            return results, "Bing"
        except Exception as e:
            last_error = str(e)
            if attempt < MAX_RETRIES:
                time.sleep(1)
    return [], f"Bing 搜索失败: {last_error}"


# ======================== 扩展查询 ========================

DOMAIN_MODIFIERS = [
    "技术原理", "最新进展", "应用案例", "产品方案",
    "系统设计", "发展趋势", "创新技术", "标准规范",
]

CONTEXT_MODIFIERS = [
    "核心技术", "如何工作", "优缺点", "案例分析",
]

CONTEXT_TEMPLATES = [
    "{query} 是什么",
    "{query} 如何工作",
    "什么是 {query}",
    "{query} 的应用",
    "{query} 最新技术",
    "{query} 发展趋势",
    "{query} 案例分析",
    "{query} 系统组成",
]


def _generate_expansion_queries(query: str, needed: int) -> list[str]:
    """双层扩展查询：L2 语境重组(低重叠) + L1 修饰词(高重叠)，交错排列"""
    l1 = [f"{query} {mod}" for mod in DOMAIN_MODIFIERS + CONTEXT_MODIFIERS]
    l2 = [tmpl.format(query=query) for tmpl in CONTEXT_TEMPLATES]
    # 交错：L2 优先（重叠率更低），L1 补充
    combined = []
    max_len = max(len(l1), len(l2))
    for i in range(max_len):
        if i < len(l2):
            q = l2[i]
            if q not in combined and q != query:
                combined.append(q)
        if i < len(l1):
            q = l1[i]
            if q not in combined:
                combined.append(q)
    return combined[:max(needed, len(combined))]


# ======================== URL 去重 ========================

def _normalize(url: str) -> str:
    return url.rstrip("/").lower()


# ======================== 主搜索入口 ========================

def search(query: str, top_n: int = 20) -> tuple[list[SearchResult], str]:
    """
    执行真实联网搜索：
    1. Bing 主查询（~10 条高质量结果）
    2. 若结果不足 top_n，用扩展查询补充
    3. 扩展词为通用暖通领域修饰词，不针对特定 query 硬编码
    返回 (结果列表, 引擎标签)
    """
    engine_label = "Bing"

    # 第 1 轮：原始 query
    main_results, _ = search_bing(query, top_n)
    if not main_results:
        return [], "无可用搜索引擎"

    # 去重
    seen = {_normalize(r.url) for r in main_results}
    all_results = list(main_results)

    # 若足够，直接返回
    if len(all_results) >= top_n:
        return all_results[:top_n], engine_label

    # 第 2 轮：扩展查询补充
    needed = top_n - len(all_results)
    expansion_queries = _generate_expansion_queries(query, needed)
    expansion_used = False

    for eq in expansion_queries:
        if len(all_results) >= top_n:
            break
        eq_results, _ = search_bing(eq, top_n)
        pre_count = len(all_results)
        for r in eq_results:
            norm = _normalize(r.url)
            if norm not in seen:
                seen.add(norm)
                all_results.append(r)
                if len(all_results) >= top_n:
                    break
        if not expansion_used and len(all_results) > pre_count:
            expansion_used = True

    if expansion_used:
        engine_label = "Bing + 扩展查询"

    return all_results[:top_n], engine_label


# ======================== 页面正文抓取 ========================

def fetch_page_content(url: str, timeout: int = 10) -> tuple[str, str, str]:
    """
    抓取页面正文并尝试提取日期。
    优先 readability-lxml；回退 BeautifulSoup 简单提取。
    返回 (正文文本, 日期字符串, 错误信息)
    """
    html = ""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        resp.raise_for_status()
        html = resp.text
    except Exception as e:
        return "", "", f"请求失败: {e}"

    # 尝试 readability-lxml
    try:
        from readability import Document
        doc = Document(html)
        content_html = doc.summary()
        soup = BeautifulSoup(content_html, "html.parser")
        text = soup.get_text(separator="\n", strip=True)
        lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
        if lines:
            return "\n".join(lines), extract_date_from_page(html, "", "", url), ""
    except Exception:
        pass

    # 回退：简单正文提取
    try:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
            tag.decompose()
        body = soup.find("body")
        if body:
            text = body.get_text(separator="\n", strip=True)
            lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
            if lines:
                return "\n".join(lines)[:5000], extract_date_from_page(html, "", "", url), ""
    except Exception as e:
        return "", "", f"正文提取失败: {e}"

    return "", "", "无法提取正文（页面可能为空或需 JS 渲染）"


def fetch_top_results(results: list[SearchResult], top_k: int = 8) -> list[SearchResult]:
    """依次抓取前 top_k 条结果的页面正文，并提取日期"""
    import sys
    for i, r in enumerate(results[:top_k]):
        if not r.url:
            r.fetch_error = "无 URL"
            continue
        body, page_date, error = fetch_page_content(r.url)
        if body:
            r.body_content = body
            r.body_fetched = True
        else:
            r.fetch_error = error if error else "正文提取失败"
        if page_date:
            r.extracted_date = page_date
        else:
            r.extracted_date = extract_date_from_page("", r.title, r.snippet, r.url)
        # 对未抓取正文的结果也尝试从标题/摘要/URL提取日期
        if not r.extracted_date:
            r.extracted_date = extract_date_from_page("", r.title, r.snippet, r.url)
        print(f"[fetch_top_results] #{i+1} title={r.title[:40]}... date={r.extracted_date or '无'}", file=sys.stderr, flush=True)
        time.sleep(0.5)
    # 对超出 top_k 的结果也用标题/摘要/URL提取日期
    for i, r in enumerate(results[top_k:], top_k):
        r.extracted_date = extract_date_from_page("", r.title, r.snippet, r.url)
        print(f"[fetch_top_results] #{i+1} (no body) title={r.title[:40]}... date={r.extracted_date or '无'}", file=sys.stderr, flush=True)
    return results
