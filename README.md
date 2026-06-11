# 途灵 Touring - AI 智能旅行规划助手

<div align="center">

**一句话开启专属旅程**

[功能特性](#功能特性) • [技术架构](#技术架构) • [快速开始](#快速开始) • [项目结构](#项目结构)

</div>

---

## 项目简介

途灵是一款 AI 驱动的智能旅行规划助手。用户只需输入目的地和旅行偏好，途灵即可自动完成景点路线串联、游玩时长规划、在地美食推荐及美团优惠信息整合，生成包含每日详细行程、导航路线和订票订餐入口的完整旅行方案。

**核心亮点**：
- 🎯 **一句话启程** — 无需复杂填写，输入目的地即可开始规划
- 🤖 **AI 智能串联** — 景点顺序、游玩时长、交通路线自动优化
- 🍜 **在地美食推荐** — 结合口味偏好与当地特色，精选餐厅
- 🧭 **一键导航** — 无需切换 App，方案内直接跳转高德导航
- 💰 **美团优惠整合** — 门票、团购一键查看，商业闭环

---

## 功能特性

### 智能规划流程

```
用户输入 → 信息提取 → 偏好采集 → 景点搜索 → 路线生成 → 美食推荐 → 完整方案
```

| 功能模块 | 说明 |
|---------|------|
| 信息提取 | LLM 从自然语言中提取目的地、天数、人数等结构化信息 |
| 偏好采集 | 出行类型、节奏偏好、预算范围、美食口味等多维度偏好 |
| 景点规划 | 基于小红书攻略频数统计 + 贪心路线优化算法 |
| 美食推荐 | LLM 筛选餐厅 + 多维度加权评分（口味、距离、排队） |
| 标题生成 | LLM 生成 15 字以内旅行氛围主标题 |

### 前端交互

- 📱 移动优先的响应式设计
- 🌊 流式响应 + 瀑布流动画，实时展示规划过程
- 🗺️ 详细行程页：时间轴 + 景区卡片 + 美食卡片 + 交通导航
- 💾 方案保存与历史查看

---

## 技术架构

### 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                      前端 (React)                        │
│  AssistantHome (对话页)  ←→  PlanDetail (详情页)         │
└─────────────────────────────────────────────────────────┘
                          ↕ SSE 流式响应
┌─────────────────────────────────────────────────────────┐
│                    后端 (FastAPI)                        │
│  ┌─────────────────────────────────────────────────┐   │
│  │            LangGraph 状态机编排                    │   │
│  │  extract → ask → collect → search → route → food │   │
│  └─────────────────────────────────────────────────┘   │
│                          ↕                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐            │
│  │ LLM 调用  │  │ 高德 API  │  │ 美团数据  │            │
│  └──────────┘  └──────────┘  └──────────┘            │
└─────────────────────────────────────────────────────────┘
```

### 技术栈

| 层级 | 技术选型 |
|------|----------|
| Agent 框架 | LangGraph + LangChain |
| LLM | DeepSeek-V4-pro |
| 后端框架 | FastAPI + Uvicorn |
| 地图服务 | 高德地图 API |
| 前端框架 | React + Vite + TailwindCSS |
| 状态管理 | React Hooks |
| 流式通信 | SSE (Server-Sent Events) |

### Agent 组件设计

| 组件 | 实现 |
|------|------|
| **LLM** | 推理任务（低温）+ 生成任务（高温） |
| **Memory** | 短期：LangGraph State；长期：localStorage |
| **Tools** | 高德地图 API + 美团数据 |
| **Planner** | LangGraph 状态机（6节点） |
| **Executor** | LLM 调用 + 贪心算法 + API 调用 |
| **Reflection** | 前置校验 + 输出校验 + 用户反馈 |

---

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- 高德地图 API Key
- DeepSeek-V4-pro API Key

### 后端启动

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
export AMAP_KEY="你的高德API Key"
export DEEPSEEK_API_KEY="你的DeepSeek API Key"

# 启动服务
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npx vite --host 0.0.0.0 --port 3000
```

### 访问

打开浏览器访问 `http://localhost:3000`

---

## 项目结构

```
travel-agent-app/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── graph.py          # LangGraph 状态机构建
│   │   │   ├── state.py          # TravelState 状态定义
│   │   │   └── nodes/
│   │   │       ├── profile.py    # 信息提取 + 偏好采集
│   │   │       ├── search.py     # 景点搜索
│   │   │       ├── route.py      # 路线规划
│   │   │       └── food.py       # 美食推荐 + 标题生成
│   │   ├── utils/
│   │   │   ├── llm_client.py     # LLM 调用封装
│   │   │   ├── gaode_client.py   # 高德地图 API
│   │   │   └── cache_manager.py  # 缓存管理
│   │   ├── main.py               # FastAPI 入口
│   │   └── config.py             # 配置管理
│   └── requirements.txt
│
└── frontend/
    ├── src/
    │   ├── views/
    │   │   ├── AssistantHome.jsx  # AI 助手对话页
    │   │   └── PlanDetail.jsx     # 详细行程页
    │   ├── components/
    │   │   ├── PoiCard.jsx        # 景区卡片
    │   │   ├── FoodCard.jsx       # 美食卡片
    │   │   ├── Timeline.jsx       # 时间轴
    │   │   └── TransportInfo.jsx  # 交通导航
    │   ├── hooks/
    │   │   └── useAgent.js        # Agent 交互 Hook
    │   └── App.jsx
    └── package.json
```

---

## API 接口

### POST /api/agent/stream

流式规划接口，SSE 返回规划过程日志。

**请求体**：
```json
{
  "user_input": "我想去杭州玩3天，2个人"
}
```

**响应**（SSE）：
```
data: {"type": "log", "content": "LLM从用户输入提取画像..."}

data: {"type": "log", "content": "检索词: 杭州 3天 2人，获取笔记 20 篇"}

data: {"type": "log", "content": "生成路线: Day1 [西湖→雷峰塔→...]"}

data: {"type": "complete", "itinerary": {...}, "travel_title": "西湖烟雨里，吃了三天鲜"}
```

---

## 配置说明

### 高德地图 API

在 [高德开放平台](https://lbs.amap.com/) 申请 Key，需要开通以下服务：
- Web 服务 API（POI 检索、路径规划）

### Deepseek-V4-pro API

在 [DeepSeek 开放平台](https://platform.deepseek.com/) 申请 API Key。
