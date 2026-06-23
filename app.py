"""Streamlit 前端 —— Research Agent Workspace（研究型 AI 搜索工作台）"""
import sys
import os
import io
import html as html_mod
import time
import textwrap
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from search_engine import search, fetch_top_results
from ranker import rank_and_filter
from summarizer import generate_summary
from config import LLMConfig

st.set_page_config(
    page_title="Research Agent Workspace",
    page_icon="⚡",
    layout="wide",
)

# ==================== Session State ====================
if "selected_result_idx" not in st.session_state:
    st.session_state.selected_result_idx = 0
if "search_executed" not in st.session_state:
    st.session_state.search_executed = False
if "search_results" not in st.session_state:
    st.session_state.search_results = None
if "summary_data" not in st.session_state:
    st.session_state.summary_data = None
if "rank_stats_data" not in st.session_state:
    st.session_state.rank_stats_data = None
if "engine_used" not in st.session_state:
    st.session_state.engine_used = ""
if "total_searched" not in st.session_state:
    st.session_state.total_searched = 0
if "fetched_count" not in st.session_state:
    st.session_state.fetched_count = 0
if "retained_count" not in st.session_state:
    st.session_state.retained_count = 0

# ==================== 导出函数 ====================

def export_summary_docx(summary, query: str) -> bytes:
    """将结构化报告导出为 DOCX 字节流"""
    from docx import Document
    from docx.shared import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()
    style = doc.styles['Normal']
    font = style.font
    font.name = 'SimSun'
    font.size = Pt(11)
    style.paragraph_format.line_spacing = 1.8

    title = doc.add_heading(f'{query} 技术研究小报', level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT

    doc.add_paragraph(f'生成日期：{date.today().isoformat()}')
    doc.add_paragraph(f'生成方式：{"LLM 生成" if summary.generated_by == "llm" else "提取式摘要"}')
    doc.add_paragraph('')

    doc.add_heading('执行摘要', level=2)
    doc.add_paragraph(summary.overview)

    if summary.core_findings:
        doc.add_heading('核心发现', level=2)
        for i, finding in enumerate(summary.core_findings, 1):
            doc.add_paragraph(f'{i}. {finding}')

    if summary.tech_items:
        doc.add_heading('技术洞察', level=2)
        table = doc.add_table(rows=1, cols=4)
        table.style = 'Light Grid Accent 1'
        hdr = table.rows[0].cells
        hdr[0].text = '技术/产品'
        hdr[1].text = '创新点'
        hdr[2].text = '来源'
        hdr[3].text = '关键参数'
        for item in summary.tech_items:
            row = table.add_row().cells
            row[0].text = item.name
            row[1].text = item.innovation
            row[2].text = f'{item.source_org} ({item.source_date})' if item.source_date else item.source_org
            row[3].text = item.key_specs

    if summary.comparison:
        doc.add_heading('趋势分析', level=2)
        for comp in summary.comparison:
            doc.add_heading(f'对比维度：{comp.dimension}', level=3)
            doc.add_paragraph(comp.comparison_text)

    doc.add_heading('结论', level=2)
    doc.add_paragraph(summary.conclusion)

    if summary.key_sources:
        doc.add_heading('参考来源', level=2)
        for src in summary.key_sources:
            doc.add_paragraph(f'{src["title"][:80]} — {src["domain"]} (相关性: {src["relevance_score"]:.1f})')

    if summary.uncertainties:
        doc.add_heading('不确定点与信息缺口', level=2)
        for u in summary.uncertainties:
            doc.add_paragraph(f'• {u}')

    if summary.suggestions:
        doc.add_heading('后续研究方向', level=2)
        for s in summary.suggestions:
            doc.add_paragraph(f'• {s}')

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()


# ==================== CSS：Research Agent Workspace 设计系统 ====================
st.markdown("""
<style>
    /* ========== Design Tokens — 色卡配色：粉 + 淡粉 + 绿 ========== */
    :root {
        --bg: #fcf8f4;
        --surface: #FFFFFF;
        --surface-alt: #f7f3ef;
        --text: #1A1A1A;
        --text-secondary: #6B6B68;
        --text-tertiary: #9A9A95;
        --primary: #646e65;
        --primary-hover: #7a8279;
        --primary-light: #cfe0da;
        --primary-gradient: linear-gradient(135deg, #646e65 0%, #919d95 100%);
        --accent-pink: #e6c1af;
        --accent-pink-light: #ecdfd2;
        --success: #8aa88d;
        --success-light: #e5f0e8;
        --warning: #c4a87d;
        --warning-light: #faf3eb;
        --danger: #c49580;
        --danger-light: #faece6;
        --border: #e0dbd0;
        --border-light: #f0ebe0;
        --shadow-sm: 0 1px 2px rgba(0,0,0,0.04);
        --shadow-md: 0 4px 12px rgba(0,0,0,0.06);
        --shadow-lg: 0 8px 30px rgba(0,0,0,0.05);
        --shadow-xl: 0 12px 40px rgba(0,0,0,0.08);
        --radius-sm: 10px;
        --radius-md: 16px;
        --radius-lg: 20px;
        --radius-xl: 24px;
        --font-heading: 'STZhongsong', '华文中宋', 'Noto Serif CJK SC', 'Source Han Serif SC', serif;
        --font-body: 'SimSun', '宋体', 'Songti SC', 'Noto Serif CJK SC', serif;
        --font-mono: 'JetBrains Mono', 'SF Mono', 'Consolas', 'Menlo', monospace;
        --transition: 200ms cubic-bezier(0.4, 0, 0.2, 1);
    }

    /* ========== Global ========== */
    .stApp { background: var(--bg); }
    .stApp header { background: transparent !important; }
    .stApp footer { display: none; }
    .main .block-container {
        padding-top: 1rem;
        padding-bottom: 2rem;
        max-width: 1280px;
    }

    body { font-family: var(--font-body); color: var(--text); }

    h1, h2, h3, h4, h5, h6 {
        font-family: var(--font-heading) !important;
        color: var(--text);
    }
    h1 { font-size: 1.8rem !important; font-weight: 700 !important; letter-spacing: 0.02em; }
    h2 { font-size: 1.35rem !important; font-weight: 650 !important; letter-spacing: 0.02em; }
    h3 { font-size: 1.15rem !important; font-weight: 600 !important; }
    h4 { font-size: 1rem !important; font-weight: 600 !important; }
    p, label, caption { font-family: var(--font-body); color: var(--text); }
    a { color: var(--primary); text-decoration: none; }
    a:hover { color: var(--primary-hover); }

    hr { border-color: var(--border); margin: 0.5rem 0; }

    ::-webkit-scrollbar { width: 5px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--text-tertiary); }

    /* ========== Animations ========== */
    @keyframes fadeSlideUp {
        from { opacity: 0; transform: translateY(16px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }
    @keyframes shimmer {
        0% { background-position: -200% 0; }
        100% { background-position: 200% 0; }
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
    @keyframes countUp {
        from { opacity: 0; transform: translateY(8px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes spin {
        from { transform: rotate(0deg); }
        to { transform: rotate(360deg); }
    }
    .animate-in {
        animation: fadeSlideUp 0.4s cubic-bezier(0.4, 0, 0.2, 1) forwards;
    }
    .animate-in-fast {
        animation: fadeSlideUp 0.25s cubic-bezier(0.4, 0, 0.2, 1) forwards;
    }
    .stagger-1 { animation-delay: 0.05s; opacity: 0; }
    .stagger-2 { animation-delay: 0.1s; opacity: 0; }
    .stagger-3 { animation-delay: 0.15s; opacity: 0; }
    .stagger-4 { animation-delay: 0.2s; opacity: 0; }
    .stagger-5 { animation-delay: 0.25s; opacity: 0; }

    /* ========== Skeleton Loading ========== */
    .skeleton {
        background: linear-gradient(90deg, var(--border-light) 25%, #ede8df 50%, var(--border-light) 75%);
        background-size: 200% 100%;
        animation: shimmer 1.5s infinite;
        border-radius: var(--radius-sm);
    }

    /* ========== Sidebar ========== */
    section[data-testid="stSidebar"] {
        background: #f7f3ef;
        border-right: 1px solid var(--border);
    }
    section[data-testid="stSidebar"] label { color: var(--text) !important; font-weight: 500 !important; }
    section[data-testid="stSidebar"] .stCaption { color: var(--text-secondary) !important; }
    section[data-testid="stSidebar"] input {
        background: var(--surface) !important;
        border-radius: var(--radius-sm) !important;
        border: 1px solid var(--border) !important;
        color: var(--text) !important;
        padding: 10px 14px !important;
        font-family: var(--font-body) !important;
        font-size: 0.88rem !important;
        transition: all var(--transition);
    }
    section[data-testid="stSidebar"] input:focus {
        border-color: var(--primary) !important;
        box-shadow: 0 0 0 3px rgba(100,110,101,0.12) !important;
        outline: none !important;
    }

    /* ========== Hero Header ========== */
    .hero-card {
        background: linear-gradient(160deg, rgba(255,255,255,0.92) 0%, rgba(248,249,251,0.96) 100%);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-radius: var(--radius-xl);
        padding: 40px 48px;
        margin: 0 0 24px 0;
        box-shadow: var(--shadow-lg);
        border: 1px solid rgba(255,255,255,0.6);
        position: relative;
        overflow: hidden;
        text-align: center;
    }
    .hero-card::before {
        content: '';
        position: absolute;
        top: -40%;
        right: -5%;
        width: 320px;
        height: 320px;
        background: radial-gradient(circle, rgba(100,110,101,0.06) 0%, transparent 70%);
        border-radius: 50%;
        pointer-events: none;
    }
    .hero-card::after {
        content: '';
        position: absolute;
        bottom: -30%;
        left: 0%;
        width: 260px;
        height: 260px;
        background: radial-gradient(circle, rgba(230,193,175,0.08) 0%, transparent 70%);
        border-radius: 50%;
        pointer-events: none;
    }
    .hero-title {
        font-family: var(--font-heading);
        font-size: 2.6rem;
        font-weight: 700;
        color: var(--text);
        letter-spacing: 0.04em;
        position: relative;
        z-index: 1;
        margin: 0 0 12px 0;
    }
    .hero-subtitle {
        font-family: var(--font-body);
        font-size: 0.92rem;
        color: var(--text-secondary);
        font-weight: 400;
        letter-spacing: 0.01em;
        position: relative;
        z-index: 1;
        margin: 0 0 18px 0;
    }
    .hero-status {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 0.82rem;
        color: var(--success);
        font-weight: 500;
        position: relative;
        z-index: 1;
        margin-bottom: 16px;
    }
    .hero-status-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: var(--success);
        box-shadow: 0 0 8px rgba(52,199,89,0.4);
        animation: pulse 2s infinite;
    }
    .hero-tags {
        display: flex;
        gap: 10px;
        flex-wrap: wrap;
        justify-content: center;
        position: relative;
        z-index: 1;
    }
    .hero-tag {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        background: var(--surface);
        border-radius: 20px;
        padding: 8px 18px;
        font-family: var(--font-body);
        font-size: 0.82rem;
        font-weight: 500;
        color: var(--text-secondary);
        box-shadow: var(--shadow-sm);
        border: 1px solid var(--border-light);
        transition: all var(--transition);
    }
    .hero-tag:hover {
        box-shadow: var(--shadow-md);
        border-color: var(--primary-light);
        transform: translateY(-1px);
    }
    .hero-tag-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        display: inline-block;
    }

    /* ========== Search Controls ========== */
    .search-section {
        background: var(--surface);
        border-radius: var(--radius-lg);
        padding: 28px 32px;
        margin: 0 0 20px 0;
        box-shadow: var(--shadow-md);
        border: 1px solid var(--border-light);
    }
    .search-label {
        font-size: 0.72rem;
        font-weight: 600;
        color: var(--text-tertiary);
        letter-spacing: 0.1em;
        text-transform: uppercase;
        margin-bottom: 20px;
    }
    /* Taller inputs */
    div[data-testid="stTextInput"] input,
    div[data-testid="stNumberInput"] input {
        background: #FFFFFF !important;
        border-radius: var(--radius-sm) !important;
        border: 1px solid var(--border) !important;
        color: var(--text) !important;
        padding: 14px 16px !important;
        font-family: var(--font-body) !important;
        font-size: 0.92rem !important;
        height: 48px !important;
        transition: all var(--transition);
    }
    div[data-testid="stTextInput"] input:focus,
    div[data-testid="stNumberInput"] input:focus {
        border-color: var(--primary) !important;
        box-shadow: 0 0 0 3px rgba(100,110,101,0.12) !important;
        outline: none !important;
        background: #FFFFFF !important;
    }
    div[data-testid="stTextInput"] label,
    div[data-testid="stNumberInput"] label {
        color: var(--text-secondary) !important;
        font-family: var(--font-heading) !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
        margin-bottom: 4px;
    }

    /* ========== Search Config Card ========== */

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF !important;
        border: 1px solid rgba(0, 0, 0, 0.04) !important;
        border-radius: 24px !important;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.03) !important;
    }
    

    /* ========== Primary Button ========== */
    div[data-testid="stButton"] > button,
    div[data-testid="baseButton-primary"] > button {
        background: rgba(245, 225, 220, 0.65) !important;
        color: #fcf8f4 !important;
        border: none !important;
        border-radius: 18px !important;
        padding: 18px 40px !important;
        font-family: var(--font-heading) !important;
        font-size: 64px !important;
        font-weight: 700 !important;
        letter-spacing: 2px !important;
        height:  40px !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.03) !important;
        transition: all 0.25s ease !important;
        cursor: pointer;
    }
    div[data-testid="stButton"] > button:hover,
    div[data-testid="baseButton-primary"] > button:hover {
        background: #F3E1DA !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.06) !important;
    }
    div[data-testid="stButton"] > button:active,
    div[data-testid="baseButton-primary"] > button:active {
        transform: translateY(0px);
        filter: brightness(0.97);
    }

    /* ========== Download Button (compact) ========== */
    div[data-testid="stDownloadButton"] > button {
        font-family: var(--font-body) !important;
        font-size: 0.95rem !important;
        font-weight: 500 !important;
        background: #FFFFFF !important;
        color: var(--text-secondary) !important;
        border: 1px solid rgba(0,0,0,0.08) !important;
        border-radius: 12px !important;
        padding: 6px 12px !important;
        height: auto !important;
        box-shadow: none !important;
        letter-spacing: 0 !important;
    }
    div[data-testid="stDownloadButton"] > button:hover {
        background: #F8F8F8 !important;
        border-color: rgba(0,0,0,0.15) !important;
        transform: none !important;
        box-shadow: none !important;
    }

    /* ========== Stats Cards ========== */
    .stat-card {
        background: var(--surface);
        border-radius: var(--radius-md);
        padding: 20px 24px;
        text-align: center;
        box-shadow: var(--shadow-sm);
        border: 1px solid var(--border-light);
        transition: all var(--transition);
        animation: fadeSlideUp 0.4s cubic-bezier(0.4, 0, 0.2, 1) forwards;
        opacity: 0;
    }
    .stat-card:hover {
        transform: translateY(-3px);
        box-shadow: var(--shadow-lg);
        border-color: var(--primary-light);
    }
    .stat-icon {
        font-size: 1.75rem;
        margin-bottom: 12px;
    }
    .stat-value {
        font-family: var(--font-heading);
        font-size: 2rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        line-height: 1.35;
        color: #b87060;
    }
    .stat-label {
        font-family: var(--font-body);
        font-size: 0.85rem;
        color: var(--text-secondary);
        font-weight: 500;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        margin-top: 6px;
    }

    /* ========== Workflow Timeline ========== */
    .workflow-bar {
        background: var(--surface);
        border-radius: var(--radius-md);
        padding: 20px 28px;
        margin: 16px 0;
        box-shadow: var(--shadow-sm);
        border: 1px solid var(--border-light);
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0;
        overflow-x: auto;
    }
    .wf-step {
        display: flex;
        align-items: center;
        gap: 8px;
        white-space: nowrap;
        font-size: 0.82rem;
        font-weight: 500;
        color: var(--text-secondary);
        padding: 6px 12px;
        border-radius: var(--radius-sm);
        transition: all var(--transition);
    }
    .wf-step.done { color: var(--success); }
    .wf-step.active { color: var(--primary); font-weight: 600; }
    .wf-step.pending { color: var(--text-tertiary); }
    .wf-arrow { color: var(--text-tertiary); margin: 0 4px; font-size: 0.75rem; }
    .wf-check {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 20px;
        height: 20px;
        border-radius: 50%;
        background: var(--success-light);
        color: var(--success);
        font-size: 0.65rem;
        font-weight: 700;
    }
    .wf-spinner {
        display: inline-block;
        width: 16px;
        height: 16px;
        border: 2px solid var(--primary-light);
        border-top: 2px solid var(--primary);
        border-radius: 50%;
        animation: spin 0.8s linear infinite;
    }
    .wf-pending-dot {
        width: 20px;
        height: 20px;
        border-radius: 50%;
        border: 2px solid var(--border);
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }

    /* ========== Results List ========== */
    .result-list-item {
        background: var(--surface);
        border-radius: var(--radius-md);
        padding: 16px 20px;
        margin: 6px 0;
        border: 1px solid var(--border-light);
        cursor: pointer;
        transition: all var(--transition);
        animation: fadeSlideUp 0.35s cubic-bezier(0.4, 0, 0.2, 1) forwards;
        opacity: 0;
    }
    .result-list-item:hover {
        border-color: var(--primary-light);
        box-shadow: var(--shadow-md);
        transform: translateX(2px);
    }
    .result-list-item.selected {
        border-color: var(--primary);
        box-shadow: 0 0 0 2px rgba(100,110,101,0.15);
        background: var(--primary-light);
    }
    .result-rank {
        font-size: 0.78rem;
        font-weight: 700;
        color: var(--primary);
        min-width: 28px;
    }
    .result-source-tag {
        display: inline-block;
        font-size: 0.68rem;
        font-weight: 500;
        padding: 2px 10px;
        border-radius: 10px;
        margin-right: 6px;
        letter-spacing: 0.02em;
    }
    .tag-gov { background: #cfe0da; color: #646e65; }
    .tag-edu { background: #e5f0e8; color: #8aa88d; }
    .tag-research { background: #faf3eb; color: #c4a87d; }
    .tag-news { background: #faece6; color: #c49580; }
    .tag-general { background: #f0ebe0; color: #6B6B68; }
    .tag-org { background: #cfe0da; color: #7a8279; }
    .tag-industry { background: #ecdfd2; color: #e6c1af; }

    /* ========== Detail Panel ========== */
    .detail-panel {
        background: var(--surface);
        border-radius: var(--radius-lg);
        padding: 24px 28px;
        border: 1px solid var(--border-light);
        box-shadow: var(--shadow-sm);
        min-height: 400px;
        position: sticky;
        top: 1rem;
    }
    .detail-empty {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        min-height: 300px;
        color: var(--text-tertiary);
        text-align: center;
    }
    .detail-empty-icon {
        font-size: 3rem;
        margin-bottom: 12px;
        opacity: 0.4;
    }

    /* ========== AI Analysis Score Cards ========== */
    .score-row {
        display: flex;
        gap: 16px;
        flex-wrap: wrap;
        margin: 20px 0;
    }
    .score-card {
        flex: 1;
        min-width: 140px;
        background: var(--surface);
        border-radius: var(--radius-md);
        padding: 20px;
        text-align: center;
        border: 1px solid var(--border-light);
        box-shadow: var(--shadow-sm);
        animation: fadeSlideUp 0.4s cubic-bezier(0.4, 0, 0.2, 1) forwards;
        opacity: 0;
    }
    .score-ring {
        position: relative;
        width: 72px;
        height: 72px;
        margin: 0 auto 8px;
    }
    .score-ring-value {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        font-size: 1.3rem;
        font-weight: 700;
        color: var(--text);
    }
    .score-label {
        font-size: 0.72rem;
        color: var(--text-secondary);
        font-weight: 500;
        letter-spacing: 0.03em;
        text-transform: uppercase;
    }
    .score-bar {
        height: 6px;
        border-radius: 3px;
        background: var(--border-light);
        margin-top: 8px;
        overflow: hidden;
    }
    .score-bar-fill {
        height: 100%;
        border-radius: 3px;
        transition: width 0.8s cubic-bezier(0.4, 0, 0.2, 1);
    }

    /* ========== Report ========== */
    .report-section {
        background: var(--surface);
        border-radius: var(--radius-lg);
        padding: 32px 36px;
        margin: 16px 0;
        border: 1px solid var(--border-light);
        box-shadow: var(--shadow-sm);
    }
    .report-section h3 {
        margin-top: 28px;
        margin-bottom: 12px;
        padding-bottom: 8px;
        border-bottom: 1px solid var(--border-light);
    }
    .report-section h3:first-child {
        margin-top: 0;
    }
    .exec-summary {
        font-size: 1.05rem;
        line-height: 1.7;
        color: var(--text);
        background: var(--primary-light);
        border-radius: var(--radius-md);
        padding: 20px 24px;
        border-left: 3px solid var(--primary);
    }

    /* ========== Agent Thinking ========== */
    .thinking-log {
        font-family: var(--font-mono);
        font-size: 0.82rem;
        color: var(--text-secondary);
        line-height: 1.8;
    }
    .thinking-log .step-ok { color: var(--success); }
    .thinking-log .step-active { color: var(--primary); font-weight: 600; }
    .thinking-log .step-pending { color: var(--text-tertiary); }

    /* ========== Search Result Card ========== */
    .result-card {
        background: var(--surface);
        border-radius: var(--radius-md);
        padding: 20px 24px;
        border: 1px solid var(--border-light);
        box-shadow: var(--shadow-sm);
        margin-bottom: 12px;
        transition: all var(--transition);
    }
    .result-card:hover {
        box-shadow: var(--shadow-md);
    }

    /* ========== Report Body ========== */
    .report-body {
        font-family: var(--font-body);
    }
    .report-body * {
        font-family: var(--font-body);
    }
    .report-body h4,
    .report-body h4 * {
        font-family: var(--font-heading) !important;
        font-size: 3.1rem !important;
    }

    /* ========== Report Card ========== */
    .report-card-title {
        font-family: var(--font-heading);
        font-size: 1.6rem;
        font-weight: 700;
        color: var(--text);
        letter-spacing: 0.02em;
    }
    /* ========== Expanders ========== */
    div[data-testid="stExpander"] {
        background: var(--surface);
        border-radius: var(--radius-sm) !important;
        border: 1px solid var(--border-light) !important;
        box-shadow: var(--shadow-sm);
        margin: 4px 0;
    }
    div[data-testid="stExpander"] details summary {
        background: #fdf2ec;
        border-radius: var(--radius-sm);
        padding: 8px 12px;
    }

    /* ========== Info/Warning boxes ========== */
    div[data-testid="stAlert"] {
        border-radius: var(--radius-sm) !important;
        border: 1px solid var(--border-light) !important;
    }

    /* ========== Dataframe ========== */
    div[data-testid="stDataFrame"] {
        border-radius: var(--radius-sm);
        overflow: hidden;
    }

    /* ========== Section Divider ========== */
    .section-heading {
        display: flex;
        align-items: center;
        gap: 12px;
        margin: 32px 0 12px 0;
    }
    .section-heading-line {
        flex: 1;
        height: 1px;
        background: var(--border);
    }
    .section-heading-label {
        font-family: var(--font-heading);
        font-size: 1.6rem;
        font-weight: 600;
        color: var(--text);
        letter-spacing: 0.04em;
        white-space: nowrap;
    }

    /* ========== Footer ========== */
    .footer {
        text-align: center;
        padding: 24px 0 8px 0;
        font-size: 0.78rem;
        color: var(--text-tertiary);
        letter-spacing: 0.04em;
    }

    /* ========== Responsive ========== */
    @media (max-width: 1024px) {
        .hero-card { padding: 28px 24px; }
        .hero-title { font-size: 1.6rem; }
        .hero-subtitle { font-size: 0.82rem; }
        .search-section { padding: 20px 24px; }
        .score-row { flex-direction: column; }
    }
    @media (max-width: 768px) {
        .hero-card { padding: 20px 16px; border-radius: var(--radius-lg); }
        .hero-title { font-size: 1.3rem; }
        .hero-tags { gap: 6px; }
        .hero-tag { padding: 6px 12px; font-size: 0.75rem; }
        .search-section { padding: 16px; }
        .stat-card { padding: 14px 16px; }
        .workflow-bar { flex-wrap: wrap; gap: 4px; }
    }
</style>
""", unsafe_allow_html=True)

# ==================== 侧边栏：LLM 配置 ====================
with st.sidebar:
    st.markdown("""
    <div style="padding:4px 0 12px 0;">
        <span style="font-size:1.05rem;font-weight:650;color:#1A1A1A;letter-spacing:-0.02em;">LLM 配置</span>
    </div>
    """, unsafe_allow_html=True)
    st.caption("接入 LLM 后报告将包含结构化技术清单与对比分析")
    st.caption("不填则使用提取式摘要")

    llm_api_key = st.text_input(
        "API Key",
        type="password",
        value=os.environ.get("LLM_API_KEY", ""),
        help="OpenAI / DeepSeek / Qwen 等兼容接口的 API Key",
    )
    llm_base_url = st.text_input(
        "Base URL",
        value=os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1"),
        help="API 地址",
    )
    llm_model = st.text_input(
        "Model",
        value=os.environ.get("LLM_MODEL", "gpt-4o-mini"),
        help="模型名，如 gpt-4o-mini / deepseek-chat / qwen-turbo",
    )

    llm_configured = bool(llm_api_key)
    if llm_configured:
        st.markdown("""
        <div style="background:#E8F8ED;border-radius:10px;padding:10px 14px;margin:8px 0;
                    color:#8aa88d;font-size:0.85rem;font-weight:500;">
            ● LLM 已配置
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background:#f0ebe0;border-radius:10px;padding:10px 14px;margin:8px 0;
                    color:#6B6B68;font-size:0.85rem;font-weight:500;">
            ○ 未配置 LLM（提取式摘要）
        </div>
        """, unsafe_allow_html=True)

    st.divider()
    st.caption("Research Agent Workspace v3")

# ==================== Hero Header ====================
st.markdown("""
<div class="hero-card animate-in">
    <div class="hero-title">暖通空调领域·技术创新研究型搜索工作台</div>
    <div class="hero-subtitle">多源搜索 · 智能筛选 · 多维评分 · 结构化报告</div>
    <div class="hero-tags">
        <span class="hero-tag">
            <span class="hero-tag-dot" style="background:#646e65;"></span> 搜索增强
        </span>
        <span class="hero-tag">
            <span class="hero-tag-dot" style="background:#8aa88d;"></span> 创新识别
        </span>
        <span class="hero-tag">
            <span class="hero-tag-dot" style="background:#c4a87d;"></span> 来源评估
        </span>
        <span class="hero-tag">
            <span class="hero-tag-dot" style="background:#e6c1af;"></span> 时效分析
        </span>
    </div>
</div>
""", unsafe_allow_html=True)

# ==================== 搜索控制区 ====================
q_col1, q_col2, q_col3 = st.columns([4, 1, 1])
with q_col1:
    query = st.text_input(
        "搜索关键词",
        value="热泵技术",
        placeholder="输入你想研究的技术主题...",
    )
with q_col2:
    search_top_n = st.number_input(
        "搜索数量",
        min_value=5, max_value=50, value=20, step=5,
        help="搜索引擎返回的最大结果数",
    )
with q_col3:
    read_top_k = st.number_input(
        "阅读数量",
        min_value=1, max_value=20, value=8, step=1,
        help="尝试读取正文的页面数",
    )

btn_col_left, btn_col_mid, btn_col_right = st.columns([1, 2, 1])
with btn_col_mid:
    search_btn = st.button("开始搜索", type="primary", use_container_width=True)

# ==================== 执行搜索 ====================
if search_btn and query.strip():
    # --- Workflow: Step 1 搜索 ---
    workflow_placeholder = st.empty()
    with workflow_placeholder.container():
        st.markdown(textwrap.dedent("""\
<div class="workflow-bar animate-in-fast">
    <div class="wf-step active">
        <span class="wf-spinner"></span> 搜索中
    </div>
    <span class="wf-arrow">→</span>
    <div class="wf-step pending"><span class="wf-pending-dot"></span> 结果筛选</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step pending"><span class="wf-pending-dot"></span> 正文提取</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step pending"><span class="wf-pending-dot"></span> 多维评分</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step pending"><span class="wf-pending-dot"></span> 报告生成</div>
</div>"""), unsafe_allow_html=True)

    t0 = time.time()

    with st.spinner(""):
        raw_results, engine_used = search(query, search_top_n)
    t1 = time.time()
    search_elapsed = round(t1 - t0, 2)
    total_searched = len(raw_results)

    if not raw_results:
        st.error("搜索失败：未能从任何搜索引擎获取结果。请检查网络连接后重试。")
        st.stop()

    # --- Workflow: Step 2 筛选 + Step 3 评分 ---
    workflow_placeholder.empty()
    with workflow_placeholder.container():
        st.markdown(textwrap.dedent(f"""\
<div class="workflow-bar animate-in-fast">
    <div class="wf-step done"><span class="wf-check">✓</span> 搜索完成 <span style="font-size:0.7rem;color:#9A9A95;">{search_elapsed}s</span></div>
    <span class="wf-arrow">→</span>
    <div class="wf-step active"><span class="wf-spinner"></span> 结果筛选</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step pending"><span class="wf-pending-dot"></span> 正文提取</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step pending"><span class="wf-pending-dot"></span> 多维评分</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step pending"><span class="wf-pending-dot"></span> 报告生成</div>
</div>"""), unsafe_allow_html=True)

    t2 = time.time()
    with st.spinner(""):
        ranked_results, rank_stats = rank_and_filter(raw_results, query)
    t3 = time.time()
    filter_elapsed = round(t3 - t2, 2)
    retained_count = rank_stats["retained"]

    if not ranked_results:
        st.warning("所有搜索结果均被过滤排除，请尝试其他关键词。")
        st.stop()

    # --- Workflow: Step 3 正文提取 ---
    workflow_placeholder.empty()
    with workflow_placeholder.container():
        st.markdown(textwrap.dedent(f"""\
<div class="workflow-bar animate-in-fast">
    <div class="wf-step done"><span class="wf-check">✓</span> 搜索完成 <span style="font-size:0.7rem;color:#9A9A95;">{search_elapsed}s</span></div>
    <span class="wf-arrow">→</span>
    <div class="wf-step done"><span class="wf-check">✓</span> 筛选完成 <span style="font-size:0.7rem;color:#9A9A95;">{filter_elapsed}s</span></div>
    <span class="wf-arrow">→</span>
    <div class="wf-step active"><span class="wf-spinner"></span> 正文提取</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step pending"><span class="wf-pending-dot"></span> 多维评分</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step pending"><span class="wf-pending-dot"></span> 报告生成</div>
</div>"""), unsafe_allow_html=True)

    t4 = time.time()
    with st.spinner(""):
        ranked_results = fetch_top_results(ranked_results, read_top_k)
    t5 = time.time()
    fetch_elapsed = round(t5 - t4, 2)
    fetched_count = sum(1 for r in ranked_results if r.body_fetched)

    # --- 正文提取后重新评分（此时已有 extracted_date） ---
    ranked_results, rank_stats = rank_and_filter(ranked_results, query)

    # --- Workflow: Step 4 评分 + Step 5 报告 ---
    workflow_placeholder.empty()
    with workflow_placeholder.container():
        st.markdown(textwrap.dedent(f"""\
<div class="workflow-bar animate-in-fast">
    <div class="wf-step done"><span class="wf-check">✓</span> 搜索完成 <span style="font-size:0.7rem;color:#9A9A95;">{search_elapsed}s</span></div>
    <span class="wf-arrow">→</span>
    <div class="wf-step done"><span class="wf-check">✓</span> 筛选完成 <span style="font-size:0.7rem;color:#9A9A95;">{filter_elapsed}s</span></div>
    <span class="wf-arrow">→</span>
    <div class="wf-step done"><span class="wf-check">✓</span> 正文提取 <span style="font-size:0.7rem;color:#9A9A95;">{fetch_elapsed}s</span></div>
    <span class="wf-arrow">→</span>
    <div class="wf-step done"><span class="wf-check">✓</span> 多维评分</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step active"><span class="wf-spinner"></span> 报告生成</div>
</div>"""), unsafe_allow_html=True)

    # 构建 LLM 配置
    llm_config = LLMConfig(
        api_key=llm_api_key,
        base_url=llm_base_url,
        model=llm_model,
    ) if llm_api_key else None

    t6 = time.time()
    with st.spinner(""):
        summary = generate_summary(
            results=ranked_results,
            query=query,
            total_searched=total_searched,
            fetched_count=fetched_count,
            retained_count=retained_count,
            engine_used=engine_used,
            llm_config=llm_config,
        )
    t7 = time.time()
    report_elapsed = round(t7 - t6, 2)

    # --- Workflow Complete ---
    total_elapsed = round(t7 - t0, 2)
    workflow_placeholder.empty()
    with workflow_placeholder.container():
        st.markdown(textwrap.dedent(f"""\
<div class="workflow-bar animate-in-fast">
    <div class="wf-step done"><span class="wf-check">✓</span> 搜索 <span style="font-size:0.7rem;color:#9A9A95;">{search_elapsed}s</span></div>
    <span class="wf-arrow">→</span>
    <div class="wf-step done"><span class="wf-check">✓</span> 筛选 <span style="font-size:0.7rem;color:#9A9A95;">{filter_elapsed}s</span></div>
    <span class="wf-arrow">→</span>
    <div class="wf-step done"><span class="wf-check">✓</span> 提取 <span style="font-size:0.7rem;color:#9A9A95;">{fetch_elapsed}s</span></div>
    <span class="wf-arrow">→</span>
    <div class="wf-step done"><span class="wf-check">✓</span> 评分</div>
    <span class="wf-arrow">→</span>
    <div class="wf-step done"><span class="wf-check">✓</span> 报告 <span style="font-size:0.7rem;color:#9A9A95;">{report_elapsed}s</span></div>
    <span style="margin-left:12px;font-size:0.75rem;color:#9A9A95;">总耗时 {total_elapsed}s</span>
</div>"""), unsafe_allow_html=True)

    # --- Store in session state ---
    st.session_state.search_executed = True
    st.session_state.search_results = ranked_results
    st.session_state.summary_data = summary
    st.session_state.rank_stats_data = rank_stats
    st.session_state.engine_used = engine_used
    st.session_state.total_searched = total_searched
    st.session_state.fetched_count = fetched_count
    st.session_state.retained_count = retained_count
    st.session_state.selected_result_idx = 0

# ==================== 展示搜索结果（如果已执行） ====================
if st.session_state.search_executed and st.session_state.search_results is not None:
    ranked_results = st.session_state.search_results
    summary = st.session_state.summary_data
    rank_stats = st.session_state.rank_stats_data
    engine_used = st.session_state.engine_used
    total_searched = st.session_state.total_searched
    fetched_count = st.session_state.fetched_count
    retained_count = st.session_state.retained_count

    # ==================== Stats Cards ====================
    m1, m2, m3, m4 = st.columns(4)
    stat_items = [
        ("🔍", html_mod.escape(query), "查询主题", "stagger-1", "#646e65"),
        ("🌐", str(total_searched), "搜索来源", "stagger-2", "#8aa88d"),
        ("📖", str(fetched_count), "已读页面", "stagger-3", "#c4a87d"),
        ("✅", str(retained_count), "输出结果", "stagger-4", "#e6c1af"),
    ]
    for col, (icon, value, label, stagger, accent) in zip([m1, m2, m3, m4], stat_items):
        with col:
            st.markdown(textwrap.dedent(f"""\
            <div class="stat-card {stagger}">
                <div class="stat-icon">{icon}</div>
                <div class="stat-value">{value}</div>
                <div class="stat-label">{label}</div>
            </div>"""), unsafe_allow_html=True)

    # ==================== AI Analysis Scores ====================
    st.markdown("""
    <div class="section-heading">
        <span class="section-heading-label">智能分析</span>
        <span class="section-heading-line"></span>
    </div>
    """, unsafe_allow_html=True)

    # Compute aggregate scores
    if ranked_results:
        avg_corr = round(sum(r.correlation_score for r in ranked_results) / max(len(ranked_results), 1) / 4.0 * 100)
        avg_innov = round(sum(r.innovation_score for r in ranked_results) / max(len(ranked_results), 1) / 2.0 * 100)
        avg_cred = round(sum(r.credibility_score for r in ranked_results) / max(len(ranked_results), 1) / 2.0 * 100)
        avg_fresh = round(sum(r.freshness_score for r in ranked_results) / max(len(ranked_results), 1) / 0.5 * 100)
    else:
        avg_corr = avg_innov = avg_cred = avg_fresh = 0

    s1, s2, s3, s4 = st.columns(4)
    score_items = [
        ("相关性", avg_corr, "#646e65", "cfe0da", "stagger-1"),
        ("创新性", avg_innov, "#8aa88d", "e5f0e8", "stagger-2"),
        ("来源可信度", avg_cred, "#c4a87d", "faf3eb", "stagger-3"),
        ("时效性", avg_fresh, "#e6c1af", "faece6", "stagger-4"),
    ]
    for col, (label, score, color, bg, stagger) in zip([s1, s2, s3, s4], score_items):
        with col:
            clamped = min(max(score, 0), 100)
            st.markdown(textwrap.dedent(f"""\
            <div class="score-card {stagger}">
                <div style="font-family:'SimSun','宋体',serif;font-size:0.82rem;font-weight:400;color:#6B6B68;letter-spacing:0.04em;text-transform:uppercase;margin-bottom:8px;">{label}</div>
                <div style="font-size:2.2rem;font-weight:700;color:{color};letter-spacing:-0.02em;line-height:1.1;">{clamped}<span style="font-size:0.9rem;font-weight:500;">/100</span></div>
                <div class="score-bar">
                    <div class="score-bar-fill" style="width:{clamped}%;background:{color};"></div>
                </div>
            </div>"""), unsafe_allow_html=True)

    # ==================== 搜索结果列表 ====================
    st.markdown("""
    <div class="section-heading">
        <span class="section-heading-label">搜索结果</span>
        <span class="section-heading-line"></span>
    </div>
    """, unsafe_allow_html=True)
    st.caption(f"按相关性从高到低排列，共 {retained_count} 条")

    source_label_map = {
        "gov": "政府", "edu": "教育", "research": "研究",
        "org": "组织", "news": "新闻", "industry": "行业",
        "general": "综合",
    }
    source_tag_class = {
        "gov": "tag-gov", "edu": "tag-edu", "research": "tag-research",
        "news": "tag-news", "org": "tag-org", "industry": "tag-industry",
        "general": "tag-general",
    }

    for i, r in enumerate(ranked_results[:retained_count]):
        source_label = source_label_map.get(r.source_type, "综合")
        body_badge = "已读取" if r.body_fetched else "仅摘要"
        body_icon = "●" if r.body_fetched else "○"
        dep_badge = "降权" if r.deprioritized else ""
        date_info = r.extracted_date if r.extracted_date else ""

        safe_title = html_mod.escape(r.title)
        safe_url = html_mod.escape(r.url)
        safe_domain = html_mod.escape(r.domain)
        safe_dep_reason = html_mod.escape(r.deprioritized_reason) if r.deprioritized_reason else ""

        # --- 结果卡片 ---
        status_color_hex = "#69B37B" if r.body_fetched else "#999"
        status_text = "● 已读取" if r.body_fetched else "○ 仅摘要"
        org_label = source_label_map.get(r.source_type, "综合")
        date_display = date_info if date_info else "—"

        dep_warning_html = ""
        if r.deprioritized:
            dep_warning_html = f'<div style="font-family:\'SimSun\',\'宋体\',serif;font-size:12px;color:#b87060;margin-top:6px;line-height:1.4;">⚠ {safe_dep_reason}</div>'

        st.markdown(f"""
        <div class="result-card">
        <div style="position:relative;">
            <div style="font-family:'SimSun','宋体',serif;font-size:1.25rem;font-weight:700;padding-right:140px;line-height:1.4;">
                <span>#{r.rank_position}</span> <a href="{safe_url}" target="_blank" style="font-family:'SimSun','宋体',serif;">{safe_title}</a>
                <span style="background:#FFFFFF;border:1px solid rgba(0,0,0,.05);border-radius:999px;padding:4px 10px;font-family:'SimSun','宋体',serif;font-size:13px;font-weight:600;color:#444;white-space:nowrap;margin-left:8px;">{html_mod.escape(org_label)}</span>
                <span style="font-family:'SimSun','宋体',serif;font-size:13px;font-weight:700;color:{status_color_hex};margin-left:6px;">{status_text}</span>
            </div>
            <div style="position:absolute;top:0;right:24px;font-size:42px;font-weight:700;color:#646e65;font-family:Georgia,'Times New Roman',serif;line-height:1;">
                {r.relevance_score:.1f}
            </div>
            <div style="font-family:'SimSun','宋体',serif;font-size:13px;font-weight:600;color:#444;margin-top:6px;line-height:1.4;max-width:calc(100% - 160px);">
                <a href="{safe_url}" target="_blank" style="color:#444;text-decoration:none;">{html_mod.escape(safe_domain)}</a>
                <span style="color:#999;margin:0 6px;">丨</span>
                <span>{date_display}</span>
                <span style="color:#999;margin:0 6px;">丨</span>
                <span>总分 {r.relevance_score:.2f} = 相关 {r.correlation_score:.2f} + 创新 {r.innovation_score:.2f} + 时效 {r.freshness_score:.2f} + 权威 {r.credibility_score:.2f}</span>
            </div>
            {dep_warning_html}
        </div>
        """, unsafe_allow_html=True)

        # 可展开：摘要 + 正文
        with st.expander("查看摘要", expanded=False):
            import re as _re
            raw = r.snippet if r.snippet else "(无摘要)"
            sentences = _re.split(r'(?<=[。！？.!?])\s*', raw)
            complete = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 4]
            snippet_text = " ".join(complete[:2]) if complete else raw
            st.markdown(f'<div style="font-family:\'SimSun\',\'宋体\',serif;font-size:0.9rem;line-height:1.6;">{html_mod.escape(snippet_text)}</div>', unsafe_allow_html=True)

        if r.body_fetched:
            with st.expander("查看正文摘录", expanded=False):
                body_preview = r.body_content[:1500]
                if len(r.body_content) > 1500:
                    body_preview += f"\n\n... (正文共 {len(r.body_content)} 字符)"
                st.markdown(f'<div style="font-family:\'SimSun\',\'宋体\',serif;font-size:0.9rem;line-height:1.6;white-space:pre-wrap;">{html_mod.escape(body_preview)}</div>', unsafe_allow_html=True)

        if r.fetch_error and not r.body_fetched:
            st.caption(f"读取失败: {r.fetch_error}")

        st.markdown('</div>', unsafe_allow_html=True)

    # ==================== 结构化报告 ====================
    # 标题行：标题 + 分割线
    st.markdown("""
    <div class="section-heading">
        <span class="report-card-title">总结小报</span>
        <span class="section-heading-line"></span>
    </div>
    """, unsafe_allow_html=True)

    # 导出按钮
    docx_bytes = export_summary_docx(summary, query)
    filename = f"{query}_技术研究小报_{date.today().strftime('%Y%m%d')}.docx"
    st.download_button(
        label="📥 导出报告",
        data=docx_bytes,
        file_name=filename,
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

    st.subheader(html_mod.escape(summary.topic))

    with st.container(border=True):
        st.markdown('<div class="report-body">', unsafe_allow_html=True)

        # Executive Summary
        st.markdown("#### 📋 执行摘要")
        st.markdown(f'<p style="font-family:\'SimSun\',\'宋体\',serif;text-indent:2em;line-height:1.8;">{html_mod.escape(summary.overview)}</p>', unsafe_allow_html=True)

        # Key Findings
        if summary.core_findings:
            st.markdown("#### 🔍 核心发现")
            for i, finding in enumerate(summary.core_findings, 1):
                st.markdown(f"**{i}.** {html_mod.escape(finding)}")

        # Tech Items (LLM mode)
        if summary.tech_items:
            st.markdown("#### ⚙️ 技术洞察")
            table_data = []
            for item in summary.tech_items:
                table_data.append({
                    "技术/产品": item.name,
                    "创新点": item.innovation,
                    "来源": f"{item.source_org} ({item.source_date})" if item.source_date else item.source_org,
                    "关键参数": item.key_specs,
                })
            st.dataframe(table_data, use_container_width=True, hide_index=True)

        # Comparison
        if summary.comparison:
            st.markdown("#### 📈 趋势分析")
            comp_data = [{"对比维度": comp.dimension, "对比内容": comp.comparison_text} for comp in summary.comparison]
            st.dataframe(comp_data, use_container_width=True, hide_index=True)

        # Conclusion
        st.markdown("#### 💡 结论")
        st.markdown(f'<p style="font-family:\'SimSun\',\'宋体\',serif;text-indent:2em;line-height:1.8;">{html_mod.escape(summary.conclusion)}</p>', unsafe_allow_html=True)

        # Key Sources
        st.markdown("#### 📚 参考来源")
        if summary.key_sources:
            for src in summary.key_sources:
                safe_src_title = html_mod.escape(src['title'][:80])
                safe_src_domain = html_mod.escape(src['domain'])
                safe_src_url = html_mod.escape(src['url'][:120])
                st.caption(f"**{safe_src_title}** `{safe_src_domain}` (相关性: {src['relevance_score']:.1f})")
                st.caption(f"  {safe_src_url}")
        else:
            st.write("暂无重要来源信息。")

        # Uncertainties
        st.markdown("#### ❓ 不确定点与信息缺口")
        if summary.uncertainties:
            for u in summary.uncertainties:
                st.markdown(f"- {html_mod.escape(u)}")
        else:
            st.write("暂无。")

        # Suggestions
        st.markdown("#### 🧭 后续研究方向")
        if summary.suggestions:
            for s in summary.suggestions:
                st.markdown(f"- {html_mod.escape(s)}")
        else:
            st.write("暂无。")

        st.markdown('</div>', unsafe_allow_html=True)

    if summary.llm_error:
        st.info(f"LLM 调用信息: {html_mod.escape(summary.llm_error)}")

    # ==================== Agent Thinking Process (折叠) ====================
    with st.expander("Agent Thinking Process", expanded=False):
        st.markdown(textwrap.dedent(f"""\
<div class="thinking-log">
    <div class="step-ok">✓ 解析查询：「{html_mod.escape(query)}」</div>
    <div class="step-ok">✓ 生成扩展查询（双层策略：语境模板 + 修饰词）</div>
    <div class="step-ok">✓ 搜索 {engine_used} — 获取 {total_searched} 条原始结果</div>
    <div class="step-ok">✓ 硬排除 + 四维评分（相关性/创新性/可信度/时效性）— 保留 {retained_count} 条</div>
    <div class="step-ok">✓ 读取 {fetched_count} 个页面正文</div>
    <div class="step-ok">✓ 降权检查（纯科普页、无标题/摘要页）</div>
    <div class="step-ok">✓ 生成 {'LLM 结构化报告' if summary.generated_by == 'llm' else '提取式摘要报告'}</div>
</div>"""), unsafe_allow_html=True)

        st.subheader("排序依据")
        st.write(rank_stats.get("ranking_basis", "—"))

        st.subheader("关键词命中统计")
        if rank_stats.get("keyword_hits"):
            for term, count in rank_stats["keyword_hits"].items():
                st.write(f"- 「{term}」: {count} 条命中")

        st.subheader("评分统计")
        st.write(f"- 含创新信号: {rank_stats.get('innovation_count', 0)} 条")
        st.write(f"- ≥ 2024年: {rank_stats.get('freshness_count', 0)} 条")
        st.write(f"- 被降权: {rank_stats.get('deprioritized', 0)} 条")

        st.subheader("排除记录")
        if rank_stats.get("excluded_reasons"):
            for item in rank_stats["excluded_reasons"][:10]:
                st.caption(f"- {html_mod.escape(item['title'])} → {html_mod.escape(item['reason'])}")
        else:
            st.caption("无排除记录。")

        st.subheader("读取失败")
        fetch_errors = [r for r in ranked_results if r.fetch_error]
        if fetch_errors:
            for r in fetch_errors[:5]:
                st.caption(f"- {html_mod.escape(r.domain)}: {html_mod.escape(r.fetch_error)}")
        else:
            st.caption("所有目标页面均已成功读取。")

elif search_btn and not query.strip():
    st.warning("请输入搜索关键词。")

# ==================== 页脚 ====================
st.markdown("""
<div class="footer">
    <div class="section-heading-line" style="margin-bottom:16px;"></div>
    Research Agent Workspace · 多源搜索 · 多维评分 · LLM 增强 · 结构化报告
</div>
""", unsafe_allow_html=True)

