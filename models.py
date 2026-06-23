"""数据结构定义"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TechItem:
    """创新技术/产品条目"""
    name: str = ""              # 技术/产品名称
    innovation: str = ""        # 创新点（30字以内）
    source_org: str = ""        # 来源机构/公司
    source_date: str = ""       # 时间
    key_specs: str = ""         # 关键性能/参数


@dataclass
class ComparisonItem:
    """技术对比条目"""
    dimension: str = ""         # 比较维度（能效/适用场景/成熟度等）
    comparison_text: str = ""   # 对比分析文字


@dataclass
class SearchResult:
    title: str
    url: str
    domain: str
    snippet: str
    relevance_score: float = 0.0
    source_type: str = "general"
    body_fetched: bool = False
    body_content: str = ""
    fetch_error: str = ""
    rank_position: int = 0
    # 多维评分明细
    correlation_score: float = 0.0
    innovation_score: float = 0.0
    freshness_score: float = 0.0
    credibility_score: float = 0.0
    # 附加信息
    extracted_date: str = ""
    deprioritized: bool = False
    deprioritized_reason: str = ""


@dataclass
class SearchState:
    query: str
    search_top_n: int = 20
    read_top_k: int = 8
    engine_used: str = ""
    total_results: int = 0
    fetched_count: int = 0
    retained_count: int = 0
    results: list = field(default_factory=list)
    keyword_hits: dict = field(default_factory=dict)
    fetch_errors: list = field(default_factory=list)
    ranking_basis: str = ""


@dataclass
class SummaryReport:
    """总结小报 —— 支持 LLM 结构化输出和提取式回退"""
    topic: str = ""
    overview: str = ""
    # 结构化技术条目（LLM 模式）
    tech_items: list = field(default_factory=list)       # list[TechItem]
    comparison: list = field(default_factory=list)        # list[ComparisonItem]
    # 提取式模式兼容
    core_findings: list = field(default_factory=list)     # list[str]
    # 通用字段
    key_sources: list = field(default_factory=list)       # list[dict]
    conclusion: str = ""
    uncertainties: list = field(default_factory=list)     # list[str]
    suggestions: list = field(default_factory=list)       # list[str]
    # 元信息
    generated_by: str = "extractive"   # "llm" 或 "extractive"
    llm_model: str = ""
    llm_error: str = ""
