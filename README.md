# 暖通智能体 · 研究型搜索原型系统

真实联网搜索 → 结果筛选 → 自动总结 → 页面展示

## 文件结构

```
research-agent/
├── app.py            # Streamlit 前端
├── search_engine.py  # 搜索引擎调用与结果解析
├── ranker.py         # 结果打分与筛选
├── summarizer.py     # 小报生成
├── models.py         # 数据结构
├── requirements.txt
└── README.md
```

## 启动方式

```bash
cd research-agent
pip install -r requirements.txt
streamlit run app.py
```

## 功能

1. 输入关键词 → 真实联网搜索（DuckDuckGo / Bing）
2. 结果相关性筛选与排序
3. 页面正文抓取（前 K 条）
4. 自动生成总结小报
5. 前端展示全部结果、小报和调试信息

## 参数

- `search_top_n`: 搜索引擎返回的最大结果数（默认 20）
- `read_top_k`: 尝试读取正文的页面数（默认 8）
