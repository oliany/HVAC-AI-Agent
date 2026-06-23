"""小报生成 —— LLM 结构化输出 + 提取式回退"""
import json
import re
from collections import Counter

from models import SearchResult, SummaryReport, TechItem, ComparisonItem
from config import LLMConfig

# ---- 提取式摘要（LLM 不可用时的回退） ----

SENT_PATTERN = re.compile(r'[^。！？；\n]+[。！？；\n]?')


def _split_sentences(text: str) -> list[str]:
    sentences = SENT_PATTERN.findall(text)
    return [s.strip() for s in sentences if len(s.strip()) >= 8]


def _tokenize(text: str) -> list[str]:
    cleaned = re.sub(r'[^一-鿿\w]', ' ', text)
    tokens = []
    for match in re.finditer(r'[一-鿿]{2,}', cleaned):
        tokens.append(match.group())
    for match in re.finditer(r'[a-zA-Z]{2,}', cleaned):
        tokens.append(match.group().lower())
    return tokens


def _compute_tf(tokens: list[str]) -> dict[str, float]:
    total = len(tokens) or 1
    counter = Counter(tokens)
    return {word: count / total for word, count in counter.items()}


def _score_sentence(sentence, tf, query_terms, position, total):
    score = 0.0
    tokens = _tokenize(sentence)
    tf_score = sum(tf.get(t, 0) for t in tokens) / (len(tokens) or 1)
    score += tf_score * 2.0
    sent_lower = sentence.lower()
    query_hits = sum(1 for t in query_terms if t.lower() in sent_lower)
    score += query_hits * 1.5
    if total > 0:
        score += (1.0 - position / total) * 0.5
    if len(sentence) < 10:
        score -= 0.3
    elif len(sentence) > 300:
        score -= 0.2
    return score


def _find_good_sentences(text, query_terms, top_n=10):
    sentences = _split_sentences(text)
    if not sentences:
        return []
    tokens = _tokenize(text)
    tf = _compute_tf(tokens)
    total = len(sentences)
    scored = [(i, _score_sentence(s, tf, query_terms, i, total), s) for i, s in enumerate(sentences)]
    scored.sort(key=lambda x: x[1], reverse=True)
    result, seen = [], set()
    for _, _, sent in scored[:top_n * 2]:
        fp = sent[:20]
        if fp not in seen:
            seen.add(fp)
            result.append(sent)
        if len(result) >= top_n:
            break
    return result


def _extract_key_sources(results, n=5):
    return [
        {"title": r.title, "domain": r.domain, "url": r.url, "relevance_score": r.relevance_score}
        for r in results[:n]
    ]


def _extractive_summary(results, query, total_searched, fetched_count, retained_count, engine_used):
    """提取式回退摘要"""
    query_terms = [t for t in re.split(r'[，,。；;、\s]+', query.strip()) if t]
    all_content = []
    for r in results:
        if r.body_content:
            all_content.append(r.body_content[:3000])
        elif r.snippet:
            all_content.append(r.snippet)
    combined_text = "\n".join(all_content)
    good_sentences = _find_good_sentences(combined_text, query_terms, top_n=12)

    findings, used = [], set()
    for sent in good_sentences:
        if len(findings) >= 8:
            break
        fp = sent[:30]
        if fp in used:
            continue
        used.add(fp)
        if len(sent) >= 15:
            findings.append(sent)
    if len(findings) < 3:
        for r in results[:5]:
            if r.snippet and len(r.snippet) >= 15:
                s = re.sub(r'\s+', ' ', r.snippet).strip()
                if s[:30] not in used:
                    used.add(s[:30])
                    findings.append(f"来源「{r.title[:30]}」：{s[:200]}")
            if len(findings) >= 5:
                break

    all_text = " ".join(findings)
    tokens = _tokenize(all_text)
    counter = Counter(tokens)
    stopwords = {"关于", "根据", "目前", "可以", "对于", "一个", "这个", "一种"}
    top_words = [w for w, _ in counter.most_common(10) if w not in stopwords]

    conclusion = (
        f"综合搜索结果，关于「{query}」的主要信息集中在以下方面："
        f"（1）{findings[0][:120]}；（2）{findings[1][:120] if len(findings) > 1 else findings[0][:120]}。"
        f"高频关键词包括：{'、'.join(top_words[:5])}。"
    ) if findings else f"关于「{query}」的信息较为有限。"

    uncertainties = []
    if fetched_count < 3:
        uncertainties.append("成功读取正文的页面数量较少，部分结论可能基于搜索摘要而非完整正文。")
    if fetched_count == 0:
        uncertainties.append("未能成功读取任何页面正文，所有发现均基于搜索摘要。")
    uncertainties.append("搜索结果受搜索引擎排序算法影响，可能存在未被检索到的重要信息。")
    uncertainties.append("搜索结果页面的时效性和准确性未经人工逐一核实。")

    innovation_count = sum(1 for r in results if r.innovation_score > 0)
    recent_count = sum(1 for r in results if r.freshness_score > 0)

    overview_parts = [
        f"本次搜索共抓取 {total_searched} 条搜索结果，"
        f"成功读取了 {fetched_count} 个页面正文，"
        f"经多维评分筛选后最终保留 {retained_count} 条结果。",
        f"当前使用的搜索引擎为 {engine_used}。",
    ]
    if innovation_count > 0:
        overview_parts.append(f"其中 {innovation_count} 条结果包含创新/技术指向信号。")
    if recent_count > 0:
        overview_parts.append(f"其中 {recent_count} 条结果可确认发布日期 ≥ 2024年。")

    suggestions = [
        f"建议尝试「{query} 最新进展」或「{query} 技术原理」等更具体的搜索词。",
    ]
    if fetched_count < 3:
        suggestions.append("当前页面正文抓取成功率较低，可增加 read_top_k 参数。")
    suggestions.append("可增大 search_top_n 参数以扩大搜索覆盖面。")

    return SummaryReport(
        topic=query,
        overview=" ".join(overview_parts),
        core_findings=findings[:8],
        key_sources=_extract_key_sources(results),
        conclusion=conclusion,
        uncertainties=uncertainties,
        suggestions=suggestions,
        generated_by="extractive",
    )


# ---- LLM 结构化摘要 ----

SYSTEM_PROMPT = """你是一名暖通（HVAC）及清洁能源领域的技术分析员。你的任务是根据联网搜索结果，生成一份结构化的研究小报。

## 核心要求
1. 只基于提供的搜索结果内容进行分析，不要编造未在结果中出现的技术名称、数据或结论。
2. 如果搜索结果中确实缺少某类信息（如没有具体产品型号、没有性能参数），在对应字段标注"未在搜索结果中找到"而非编造。
3. 使用中文输出，技术术语可保留英文。
4. 严格按照指定的 JSON 格式输出，不要输出任何 JSON 之外的内容。

## JSON Schema
{
  "topic": "查询主题（含时间范围：近三年 2024-2026）",
  "overview": "检索概况：共多少条结果，筛选后保留多少，实际采样多少，来源类型分布概况",
  "tech_items": [
    {
      "name": "技术或产品名称",
      "innovation": "创新点（30字以内）",
      "source_org": "来源机构/公司",
      "source_date": "时间（如可提取）",
      "key_specs": "关键性能/参数（如 COP值、功率、效率等数值，无可标注'未提供'）"
    }
  ],
  "comparison": [
    {
      "dimension": "比较维度（如能效、适用场景、成熟度）",
      "comparison_text": "基于搜索结果的对比分析（200字以内）"
    }
  ],
  "conclusion": "该细分领域近三年创新活跃度总体判断、主流技术方向归纳、有潜力的方向（300字以内）",
  "uncertainties": ["不确定点或信息缺口1", "不确定点2"],
  "suggestions": ["后续检索建议1", "后续检索建议2"]
}

## 注意事项
- tech_items 列出至少 3 项在搜索结果中实际出现的不同技术或产品，若不足 3 项则如实列出。
- comparison 列出 2-3 个维度的对比，若信息不足以对比则标注"搜索结果中可对比的信息不足"。
- uncertainties 应具体指出本次搜索未覆盖的方向或缺少的数据，而非泛泛而谈。
- suggestions 应给出具体可执行的关键词或数据源建议。"""


def _build_llm_prompt(query: str, results: list, total_searched: int,
                      fetched_count: int, retained_count: int, engine_used: str) -> str:
    """构建发送给 LLM 的提示词"""
    # 收集统计信息
    source_types = Counter(r.source_type for r in results)
    source_dist = "、".join(f"{t}:{c}条" for t, c in source_types.most_common())
    innovation_count = sum(1 for r in results if r.innovation_score > 0)
    recent_count = sum(1 for r in results if r.freshness_score > 0)

    # 收集正文内容
    content_parts = []
    for i, r in enumerate(results[:10], 1):
        entry = f"--- 来源{i} ---\n"
        entry += f"标题: {r.title}\n"
        entry += f"域名: {r.domain} ({r.source_type})\n"
        if r.extracted_date:
            entry += f"日期: {r.extracted_date}\n"
        entry += f"摘要: {r.snippet}\n"
        if r.body_content:
            entry += f"正文(前2000字): {r.body_content[:2000]}\n"
        content_parts.append(entry)

    results_text = "\n".join(content_parts)

    user_prompt = f"""## 搜索主题
{query}

## 搜索统计
- 搜索引擎: {engine_used}
- 原始结果数: {total_searched}
- 筛选后保留: {retained_count}
- 成功读取正文: {fetched_count}
- 来源类型分布: {source_dist}
- 含创新信号的结果: {innovation_count} 条
- 可确认 ≥2024 年: {recent_count} 条

## 搜索结果内容
{results_text}

请根据以上内容生成结构化研究小报 JSON。"""
    return user_prompt


def _call_llm(config: LLMConfig, system_prompt: str, user_prompt: str) -> tuple[str, str]:
    """调用 LLM API，返回 (json_string, error_string)"""
    try:
        from openai import OpenAI
    except ImportError:
        return "", "openai 包未安装，请执行 pip install openai"

    try:
        client = OpenAI(api_key=config.api_key, base_url=config.base_url)
        response = client.chat.completions.create(
            model=config.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            timeout=config.timeout,
        )
        content = response.choices[0].message.content.strip()
        # 尝试提取 JSON（有些模型会在 JSON 外加 ```json 标记）
        if content.startswith("```"):
            content = re.sub(r'^```(?:json)?\s*', '', content)
            content = re.sub(r'\s*```$', '', content)
        return content, ""
    except Exception as e:
        return "", str(e)


def _parse_llm_json(json_str: str, query: str, results: list, config: LLMConfig) -> SummaryReport:
    """解析 LLM 返回的 JSON 为 SummaryReport"""
    try:
        data = json.loads(json_str)
    except json.JSONDecodeError:
        return SummaryReport(
            topic=query,
            overview="LLM 返回了非 JSON 格式的内容，请检查模型配置。",
            generated_by="llm",
            llm_model=config.model,
            llm_error=f"JSON 解析失败，原始返回: {json_str[:300]}",
        )

    tech_items = []
    for item in data.get("tech_items", []):
        tech_items.append(TechItem(
            name=item.get("name", ""),
            innovation=item.get("innovation", ""),
            source_org=item.get("source_org", ""),
            source_date=item.get("source_date", ""),
            key_specs=item.get("key_specs", ""),
        ))

    comparison = []
    for item in data.get("comparison", []):
        comparison.append(ComparisonItem(
            dimension=item.get("dimension", ""),
            comparison_text=item.get("comparison_text", ""),
        ))

    return SummaryReport(
        topic=data.get("topic", query),
        overview=data.get("overview", ""),
        tech_items=tech_items,
        comparison=comparison,
        key_sources=_extract_key_sources(results),
        conclusion=data.get("conclusion", ""),
        uncertainties=data.get("uncertainties", []),
        suggestions=data.get("suggestions", []),
        generated_by="llm",
        llm_model=config.model,
    )


# ---- 主入口 ----

def generate_summary(
    results: list,
    query: str,
    total_searched: int,
    fetched_count: int,
    retained_count: int,
    engine_used: str,
    llm_config: LLMConfig = None,
) -> SummaryReport:
    """
    生成总结小报。
    优先使用 LLM 生成结构化报告；若 LLM 不可用或失败，回退到提取式摘要。
    """
    # 尝试 LLM
    if llm_config and llm_config.is_configured:
        user_prompt = _build_llm_prompt(
            query, results, total_searched, fetched_count, retained_count, engine_used
        )
        json_str, error = _call_llm(llm_config, SYSTEM_PROMPT, user_prompt)
        if json_str and not error:
            report = _parse_llm_json(json_str, query, results, llm_config)
            if report.conclusion or report.tech_items:
                return report
            # JSON 解析成功但内容为空 → 回退
        # LLM 失败，回退
        fallback = _extractive_summary(results, query, total_searched, fetched_count, retained_count, engine_used)
        fallback.llm_error = error
        fallback.llm_model = llm_config.model
        return fallback

    # 无 LLM 配置，直接提取式
    return _extractive_summary(results, query, total_searched, fetched_count, retained_count, engine_used)
