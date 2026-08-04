# 🎵 AI 音乐助手

> **"懂歌，更懂为什么好听"** — 基于 Spotify 114,000 首真实数据的智能音乐科普平台

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.3-green)](https://flask.palletsprojects.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-orange)](https://langchain.com/)
[![XGBoost](https://img.shields.io/badge/XGBoost-1.7-red)](https://xgboost.readthedocs.io/)

---

## 📖 产品简介

AI 音乐助手让你不只是"觉得一首歌好听"，而是真正理解它为什么好听。

选中一首歌，AI 会从 9 个音频维度（舞动感、能量、情绪效价…）拆解它的流行度密码，生成通俗易懂的分析报告和音乐百科。内嵌的 AI 对话助手可以随时搜索 114,000 首 Spotify 歌曲、推荐好歌、甚至用遗传算法帮你"优化"一首歌的参数。

---

## ✨ 核心功能

围绕 **"帮助用户理解一首歌为什么好听"** 这一产品目标，系统设计了四个核心功能模块。

### 🔍 智能歌曲搜索

系统将 114,000 首 Spotify 真实歌曲数据加载为内存级数据库，并封装为 LangGraph 工具。用户可以用自然语言自由表达搜索意图——无论是按歌手名、歌曲名、流派查询，还是按流行度范围、音频特征值范围进行多维筛选，AI Agent 都会自动解析意图并调用搜索工具，从曲库中匹配符合条件的歌曲，以前端卡片列表的形式呈现。每张歌曲卡片均为可点击入口，点击后进入完整的深度分析视图。

> 💡 Agent 在系统提示词中被严格约束为必须通过工具搜索真实曲库，而非依赖大模型自身的训练记忆推荐歌曲，从而杜绝了"幻觉推荐"的问题。

<p align="center">
  <img src="images/AI音乐助手首页.png" alt="AI音乐助手首页" width="800"/>
</p>

<p align="center"><em>图 1 · AI 音乐助手首页</em></p>

<p align="center">
  <img src="images/向AI音乐助手询问.png" alt="向音乐助手询问" width="800"/>
</p>

<p align="center"><em>图 2 · 向音乐助手询问</em></p>

<p align="center">
  <img src="images/音乐助手对问题的回答.png" alt="音乐助手对问题的回答" width="800"/>
</p>

<p align="center"><em>图 3 · 音乐助手对问题的回答</em></p>

### 🔬 音乐特征深度分析

当用户选中一首歌曲后，系统进入分析视图，从多个维度对该歌曲进行可视化拆解：

- **流行度仪表盘**：圆形进度条展示流行度得分（0-100），并标注其在 114,000 首歌曲数据集中的百分位排名
- **多维特征雷达图**：将舞蹈性、能量、情绪效价等 9 个音频维度绘制为雷达图，并与数据集中位数形成对比叠层
- **特征拆解卡片**：9 个音频维度各自对应一张解释卡片，标注具体数值与含义说明，异常偏离中位数的特征自动高亮为绿色

<p align="center">
  <img src="images/音乐特征可视化页.png" alt="音乐特征可视化页" width="800"/>
</p>

<p align="center"><em>图 4 · 音乐特征可视化页</em></p>

<p align="center">
  <img src="images/音乐特征拆解图.png" alt="音乐特征拆解图" width="800"/>
</p>

<p align="center"><em>图 5 · 音乐特征拆解图</em></p>

随后，Agent 会根据当前歌曲的完整特征数据，调用大语言模型生成三段自然语言解读——第一段概述该歌曲的整体听感画像，第二段逐项分析各特征对流行度的正负向影响，第三段总结该歌曲在市场中的定位与受众偏好——从而使用户不仅看到数据，更理解数据背后的含义。

<p align="center">
  <img src="images/AI对音乐的分析.png" alt="AI对音乐的分析" width="800"/>
</p>

<p align="center"><em>图 6 · AI 对音乐的分析</em></p>

### 📐 遗传算法参数优化

在分析视图的基础上，系统进一步提供了 **"优化这首歌"** 的入口。用户可设定优化方向（如"提高能量感"、"更主流化"、"最大化流行度"等预设方向），系统后台启动遗传算法，以当前歌曲的音频特征为起点，通过 K-prototypes 确保音乐的风格不变，应用选择、交叉、变异操作在参数空间中迭代搜索更优的特征组合。

遗传算法的适应度函数由训练好的 XGBoost 回归模型担任，每一代种群个体的流行度预测值即为适应度得分。搜索完成后，系统返回优化前后的特征对比、流行度变化量以及关键调整项的具体变化幅度，帮助用户理解"如果要让这首歌更受欢迎，应该往什么方向调整哪些参数"。

<p align="center">
  <img src="images/音乐优化页.png" alt="音乐优化页" width="800"/>
</p>

<p align="center"><em>图 7 · 音乐优化页</em></p>

<p align="center">
  <img src="images/音乐优化结果与AI解读.png" alt="音乐优化结果与 AI 解读" width="800"/>
</p>

<p align="center"><em>图 8 · 音乐优化结果与 AI 解读</em></p>

### 💬 AI 对话助手

整个平台内嵌了一个基于 DeepSeek 的 AI 对话助手，支持两种工作模式：

- **主对话模式**：配备完整的工具集（数据库搜索、流行度预测、GA 优化、风格查询），可响应用户的搜索、推荐、分析、优化等各类请求
- **侧边栏解释模式**：在分析页浏览歌曲详情时，划选任意文字即可唤起右侧 AI 抽屉——此时 Agent 不调用搜索工具，仅凭音乐领域知识对选中内容进行概念解释和深入讨论，充当"随身音乐百科"

两种模式的切换由前后端协同控制，主对话模式的 Agent 拥有全部四件工具，侧边栏模式则挂载一个精简版 Agent，确保在不同场景下既能满足需求又不引入不必要的工具调用开销。

<p align="center">
  <img src="images/侧边栏AI的使用展示.png" alt="侧边栏 AI 的使用展示" width="800"/>
</p>

<p align="center"><em>图 9 · 侧边栏 AI 的使用展示</em></p>

### 📱 全平台适配
- 手机 / 平板 / 桌面完美响应式
- 支持局域网内多设备访问

---

## 🚀 快速开始

### 环境要求

- Python 3.10+
- pip 或 conda

### 安装与启动

```bash
# 1. 进入项目目录
cd AI音乐助手

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 DeepSeek API Key（AI 功能依赖大模型，必须配置）
#    Windows PowerShell:  $env:DEEPSEEK_API_KEY = "你的Key"
#    macOS / Linux:       export DEEPSEEK_API_KEY="你的Key"
#    或将 .env.example 复制为 .env 并填入 Key

# 4. 启动（模型 .pkl 与数据集 csv 均已在仓库根目录，无需额外准备）
python app.py
```

启动后终端打印访问地址：
```
本机访问: http://localhost:5000
局域网访问: http://192.168.x.x:5000
```

### 目录结构

```
AI音乐助手/
├── app.py                      # Flask 后端（路由 + 模型加载）
├── agent.py                    # LangGraph Agent（工具 + 系统提示词）
├── index.html                  # 前端单页应用
├── static/                     # 静态资源（样式 / 脚本 / 图片 / 视频）
├── images/                     # 功能演示图（README 使用）
├── kproto_clustering_model.pkl # K-Prototypes 聚类模型
├── xgboost_spotify_best_model.pkl # XGBoost 流行度预测模型
├── spotify_preprocessor.pkl    # 数据预处理器
├── spotify114000.csv           # Spotify 114,000 首歌曲数据集
├── requirements.txt            # Python 依赖
├── .env.example                # 环境变量示例（复制为 .env 使用）
├── PRD.md                      # 产品需求文档
└── README.md                   # 本文件
```

---

## 🎯 使用指南

### 1. 分析一首歌
打开页面 → 点击任意 Demo 歌曲卡片 → 自动进入分析视图：
- 歌曲信息 + 流行度徽章
- 多维特征雷达图
- 音频特征拆解卡片
- AI 特征分析（自动加载）
- 音乐百科（自动加载）

### 2. 搜索歌曲
在聊天框输入「找 Taylor Swift 的歌」→ AI 自动搜索 → 返回可点击卡片 → 点击进入分析

### 3. 和 AI 讨论
- 首页聊天面板：输入问题，AI 回答
- 分析页：选中任意文字 → 点"问 AI" → 右侧抽屉弹出 → AI 解释
- 支持概念解释、特征讨论、优化建议

### 4. 优化歌曲参数
分析页点击「优化这首歌」→ 选择优化方向 → 调整特征滑块 → 开始优化 → 查看前后对比

---

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────┐
│                    前端                      │
│    index.html (响应式 SPA)                   │
│    Chart.js (雷达图) + 骨架屏 + 动画         │
└─────────────────┬───────────────────────────┘
                  │ HTTP (相对路径)
┌─────────────────▼───────────────────────────┐
│                Flask 后端                     │
│  /api/ai-chat-agent   (LangGraph Agent)      │
│  /api/ai-chat-explain (侧边栏解释模式)        │
│  /api/analyze-song    (双路并行分析)          │
│  /api/optimize        (GA 优化)              │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│           LangGraph Agent                    │
│  DeepSeek v4-flash + Function Calling        │
│  ├─ query_database   (114k 歌曲搜索)         │
│  ├─ predict_popularity (XGBoost 预测)        │
│  ├─ run_ga_optimization (遗传算法)           │
│  └─ get_cluster_info (风格查询)              │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│              ML 模型层                        │
│  K-Prototypes (聚类) + XGBoost (回归)        │
│  Spotify 114k Dataset (CSV)                  │
└─────────────────────────────────────────────┘
```

---

## 🎨 设计系统

采用 Spotify 深色主题 (`#121212`)，Spotify Green (`#1ed760`) 为主色调。

| Token | 值 | 用途 |
|-------|-----|------|
| `--bg-base` | `#121212` | 页面底色 |
| `--bg-surface` | `#181818` | 卡片底色 |
| `--accent` | `#1ed760` | 强调色 / 高流行度 |
| `--warning` | `#ffa42b` | 中等流行度 |
| `--danger` | `#f15e6c` | 低流行度 |

---

## 📊 音频特征速查

| 特征 | 英文 | 范围 | 说明 |
|------|------|------|------|
| 舞动感 | danceability | 0-1 | 越高越适合跳舞 |
| 能量 | energy | 0-1 | 金属乐 >0.9，古典 <0.3 |
| 情感效价 | valence | 0-1 | 0=悲伤，1=快乐 |
| 原声度 | acousticness | 0-1 | 电子乐 <0.1，民谣 >0.5 |
| 器乐度 | instrumentalness | 0-1 | >0.5 大概率无人声 |
| 现场感 | liveness | 0-1 | >0.8 可能为现场录音 |
| 语言感 | speechiness | 0-1 | >0.33 含说唱，>0.66 纯口语 |
| 响度 | loudness | -60~0 dB | 主流流行 -4~-10 |
| 速度 | tempo | BPM | 流行乐多在 100-130 |

---

