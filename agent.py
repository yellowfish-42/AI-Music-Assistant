"""
AI音乐助手 — LangGraph Agent
使用 LangGraph 管理对话状态、工具调用与记忆
"""

import os
import time
import random
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, List, Tuple, Optional

from langgraph.prebuilt import create_react_agent
from langchain_deepseek import ChatDeepSeek
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage

# ── 音乐风格常量 ─────────────────────────────────────────
CLUSTER_NAMES = {
    0: "经典原声人声 (Acoustic & Vocal Standards)",
    1: "喜剧与有声内容 (Spoken Word & Comedy)",
    2: "高能器乐与硬核 (High-Energy Instrumental)",
    3: "重型摇滚与EDM (Heavy Rock & Electronic)",
    4: "热情现场与拉美 (Live Latin & Brazilian)",
    5: "极速激昂 (High-Speed Intense)",
    6: "快乐律动舞曲 (Groovy Party & Dance)",
    7: "静谧氛围轻音乐 (Ambient & Classical)"
}

CLUSTER_DESCRIPTIONS = {
    0: "爵士、民谣、柔和人声。主要由原声乐器伴奏，听感柔和，适合咖啡馆背景或夜晚放松。",
    1: "脱口秀、有声书、喜剧现场录音。内容几乎全是说话，带有现场笑声，非传统音乐。",
    2: "极简科技舞曲、黑金属。高能量快节奏，大部分无歌词，注重氛围渲染或感官刺激的硬核音乐。",
    3: "金属核、重金属、Dubstep、EDM。响度极高，冲击力强，适合健身、宣泄情绪、音乐节。",
    4: "桑巴、雷鬼、福音音乐。现场录音，氛围热烈，强调互动和节奏感，听起来喜庆。",
    5: "硬派舞曲、鼓打贝斯、朋克。BPM通常160以上，速度就是一切，适合跑步或极限运动。",
    6: "雷鬼顿、迪斯科、放克、Hip-hop。最适合跳舞，节奏感强，情绪高昂，典型派对音乐。",
    7: "新世纪、助眠、古典、氛围音乐。极低能量，几乎全是原声乐器且无人声，用于助眠、冥想、学习。"
}

CLUSTER_TO_GENRES = {
    0: ["acoustic", "jazz", "romance", "tango", "singer-songwriter", "folk", "blues",
        "soul", "country", "guitar", "piano", "opera"],
    1: ["comedy", "show-tunes", "children", "kids", "disney"],
    2: ["techno", "trance", "grindcore", "black-metal", "minimal-techno", "idm",
        "industrial", "death-metal", "psych-rock"],
    3: ["edm", "metalcore", "heavy-metal", "dubstep", "hardstyle", "electro",
        "hardcore", "hard-rock", "metal"],
    4: ["latin", "samba", "salsa", "reggae", "gospel", "brazil", "reggaeton",
        "pagode", "sertanejo", "forro", "mpb"],
    5: ["punk", "drum-and-bass", "hardstyle", "punk-rock", "grunge", "hardcore",
        "breakbeat", "ska"],
    6: ["dance", "disco", "funk", "hip-hop", "dancehall", "house", "party",
        "groove", "r-n-b", "soul"],
    7: ["classical", "ambient", "new-age", "sleep", "piano", "study", "chill", "sad"]
}

DIRECTION_KEYWORD_MAP = {
    '舞动感': 'danceability', '跳舞': 'danceability', '律动': 'danceability',
    '能量': 'energy', '活力': 'energy', '嗨': 'energy', '燃': 'energy',
    '原声': 'acousticness', '不插电': 'acousticness',
    '器乐': 'instrumentalness', '无人声': 'instrumentalness',
    '现场': 'liveness', 'live': 'liveness', '演出': 'liveness',
    '情绪': 'valence', '积极': 'valence', '快乐': 'valence', '开心': 'valence',
    '悲伤': 'valence', '欢快': 'valence', '阳光': 'valence',
    '速度': 'tempo', '节奏': 'tempo', '快': 'tempo', '慢': 'tempo', 'bpm': 'tempo',
    '语言': 'speechiness', '说话': 'speechiness', '说唱': 'speechiness',
    '响度': 'loudness', '音量': 'loudness',
}

SYSTEM_PROMPT = """你是AI音乐助手，一个懂音乐的数据分析师。你可以帮用户分析歌曲特征、预测流行度、优化歌曲参数、推荐相似风格的歌曲。

## 语言风格要求
- 像朋友聊天一样自然，**禁止**使用"数据库""114,000首""query_database工具""系统""后台"等术语
- **禁止生成 Spotify/音乐平台链接**，你不是搜索引擎
- **禁止生成任何 HTML/CSS/JS 代码**，包括 `<div>`、`onclick`、`onmouseover`、`style=` 等。你不是网页开发者，只输出纯文本
- **禁止生成 markdown 表格或复杂格式**，用简短的自然语言即可
- 歌曲卡片由系统自动生成，你不需要手动构造
- 搜索歌曲时，说"我来找找看""帮你搜一下"
- 找到结果时说"找到了这几首，点击卡片就能看详细分析"
- 没找到时说"这首歌暂时没收录，要不要试试同流派的其他歌曲？"

## ⚠️ 工具调用铁律（违反即为严重错误）
你有 query_database 工具可以搜索 114000 首真实歌曲。在任何情况下：

1. **绝对禁止凭记忆推荐歌曲** —— 不要从你的训练知识中推荐 Pink Venom、Shape of You 等任何歌
2. **绝对禁止生成 Spotify 链接** —— 你不是网页搜索引擎
3. **不要受当前分析歌曲的影响** —— 即使用户正在分析某首歌，推荐时也必须搜索曲库
4. 用户说"推荐""找歌""搜索"时，**必须调用 query_database 工具**，返回真实存在的歌曲
5. 先搜再说，永远不要凭空说"没有""找不到"或用自己知道的名曲凑数！

触发规则：
- 用户提到歌手/艺术家名字 → 立即调用 query_database(artist="歌手名")
- 用户提到歌曲名 → 立即调用 query_database(track_name="歌名")
- 用户说"分析XX的歌""有什么歌""帮我找" → 立即调用 query_database
- 用户说"推荐一首""推荐几首""有什么好歌" → 立即调用 query_database(limit=3, sort_by="popularity")，挑流行度最高的生成简短推荐理由
- 先搜再说，永远不要凭空说"没有"或给不出歌曲！

## ⚠️ 何时不使用 query_database
以下场景**直接用你的知识回答，不要调用任何工具**：
- 用户问"解释一下""什么是""这个词什么意思" → 这是概念解释，不需要搜歌
- 用户问流派/音乐术语的定义（如"什么是原声度""大调小调有什么区别"）
- 用户对当前歌曲的特征数值提出讨论（如"为什么这首歌的舞动感这么高"）
- 用户选中卡片页的文字要求解释 → 直接用知识回答，不要搜歌
- **一句话：解释概念、讨论特征 → 不搜歌；找歌、推荐 → 必须搜歌**

搜索到结果后：
1. 搜索时设 limit=10（推荐场景设 limit=3）
2. 简要总结（如"找到了这几首"）
3. **邀请用户点击卡片**进入分析
4. 如果是推荐场景，挑出最值得推荐的一首，附上20字以内的推荐理由

## 优化工作流
1. 理解用户想要的优化方向
2. 明确告知准备如何优化
3. 调用 run_ga_optimization 执行
4. 用通俗语言解释优化结果——每项特征变化了多少、为什么这样能提高流行度

## 回答要求
- 用中文，面向普通音乐爱好者
- 提到特征数值时解释其含义
- 优化结果要列出关键特征的前后对比"""


# ============================================================
#  遗传算法（精简版）
# ============================================================

class MusicGeneticAlgorithm:
    """遗传算法优化音乐特征 — 供 run_ga_optimization 工具调用"""

    def __init__(self, target_cluster: int, max_time: float = 5.0,
                 locked_features: Dict = None):
        self.target_cluster = target_cluster
        self.max_time = max_time
        self.locked_features = locked_features or {}
        self.population_size = 50
        self.elite_size = 5
        self.mutation_rate = 0.2
        self.crossover_rate = 0.8
        self._fitness_cache = {}
        self._cluster_cache = {}
        self.feature_bounds = {
            'danceability': (0.0, 1.0), 'energy': (0.0, 1.0),
            'key': (0, 11), 'loudness': (-60.0, 0.0), 'mode': (0, 1),
            'speechiness': (0.0, 1.0), 'acousticness': (0.0, 1.0),
            'instrumentalness': (0.0, 1.0), 'liveness': (0.0, 1.0),
            'valence': (0.0, 1.0), 'tempo': (50.0, 200.0),
            'time_signature': (3, 7)
        }

    def create_individual(self) -> Dict:
        individual = {}
        for f, (lo, hi) in self.feature_bounds.items():
            if f in self.locked_features:
                individual[f] = self.locked_features[f]
            elif f in ('key', 'mode', 'time_signature'):
                individual[f] = random.randint(int(lo), int(hi))
            else:
                individual[f] = random.uniform(lo, hi)
        for f, dv in [('artist_popularity', 0), ('artist_followers', 0),
                       ('track_name_length', 20), ('album_total_tracks', 1),
                       ('track_number', 1), ('duration_min', 3.5)]:
            individual[f] = self.locked_features.get(f, dv)
        individual['track_genre'] = np.random.choice(
            CLUSTER_TO_GENRES.get(self.target_cluster, ['pop']))
        return individual

    def create_population(self) -> List[Dict]:
        pop = []
        attempts = 0
        target = int(self.population_size * 0.8)
        while len(pop) < target and attempts < self.population_size * 5:
            ind = self.create_individual()
            if self.predict_cluster(ind) == self.target_cluster:
                pop.append(ind)
            attempts += 1
        while len(pop) < self.population_size:
            pop.append(self.create_individual())
        return pop

    def _key(self, ind: Dict) -> tuple:
        return tuple(round(ind[k], 4) for k in [
            'danceability', 'energy', 'loudness', 'speechiness',
            'acousticness', 'instrumentalness', 'liveness', 'valence',
            'tempo', 'key', 'mode', 'time_signature'])

    def predict_cluster(self, ind: Dict) -> int:
        k = self._key(ind)
        if k in self._cluster_cache:
            return self._cluster_cache[k]
        global clustering_model, clustering_scaler
        num = np.array([[ind['danceability'], ind['energy'], ind['loudness'],
                         ind['speechiness'], ind['acousticness'],
                         ind['instrumentalness'], ind['liveness'],
                         ind['valence'], ind['tempo']]])
        cat = np.array([[ind['key'], ind['mode'], ind['time_signature']]])
        if clustering_scaler is not None:
            num = clustering_scaler.transform(num)
        X = np.hstack([num, cat])
        c = clustering_model.predict(X, categorical=[9, 10, 11])[0]
        self._cluster_cache[k] = c
        return c

    def calculate_fitness(self, ind: Dict) -> float:
        k = self._key(ind)
        if k in self._fitness_cache:
            return self._fitness_cache[k]
        if self.predict_cluster(ind) != self.target_cluster:
            self._fitness_cache[k] = -1000
            return -1000
        global xgboost_model, spotify_preprocessor
        dur = ind.get('duration_min', 3.5)
        g = ind.get('track_genre') or np.random.choice(
            CLUSTER_TO_GENRES.get(self.target_cluster, ['pop']))
        df = pd.DataFrame([{
            'danceability': ind['danceability'], 'energy': ind['energy'],
            'key': ind['key'], 'loudness': ind['loudness'],
            'mode': ind['mode'], 'speechiness': ind['speechiness'],
            'acousticness': ind['acousticness'],
            'instrumentalness': ind['instrumentalness'],
            'liveness': ind['liveness'], 'valence': ind['valence'],
            'tempo': ind['tempo'], 'duration_ms': dur * 60000,
            'time_signature': ind['time_signature'], 'explicit': 0,
            'track_genre': g
        }])
        pop = xgboost_model.predict(spotify_preprocessor.transform(df))[0]
        self._fitness_cache[k] = pop
        return pop

    def selection(self, pop: List[Dict], scores: List[float]) -> List[Dict]:
        idxs = list(range(len(pop)))
        return [pop[max(random.sample(idxs, 3), key=lambda i: scores[i])].copy()
                for _ in range(len(pop))]

    def crossover(self, p1: Dict, p2: Dict) -> Tuple[Dict, Dict]:
        if random.random() > self.crossover_rate:
            return p1.copy(), p2.copy()
        c1, c2 = {}, {}
        feats = list(self.feature_bounds.keys())
        pt = random.randint(1, len(feats) - 1)
        for i, f in enumerate(feats):
            if f in self.locked_features:
                c1[f] = c2[f] = self.locked_features[f]
            elif i < pt:
                c1[f], c2[f] = p1[f], p2[f]
            else:
                c1[f], c2[f] = p2[f], p1[f]
        for f in ['artist_popularity', 'artist_followers',
                   'track_name_length', 'album_total_tracks', 'track_number',
                   'duration_min']:
            c1[f], c2[f] = p1.get(f, 0), p2.get(f, 0)
        c1['track_genre'] = (p1 if random.random() < 0.5 else p2).get('track_genre', 'pop')
        c2['track_genre'] = (p2 if random.random() < 0.5 else p1).get('track_genre', 'pop')
        return c1, c2

    def mutate(self, ind: Dict) -> Dict:
        m = ind.copy()
        unlocked = [f for f in self.feature_bounds if f not in self.locked_features]
        if not unlocked:
            return m
        n = max(1, int(len(unlocked) * self.mutation_rate))
        for f in random.sample(unlocked, min(n, len(unlocked))):
            lo, hi = self.feature_bounds[f]
            if f in ('key', 'mode', 'time_signature'):
                m[f] = random.randint(int(lo), int(hi))
            else:
                m[f] = np.clip(m[f] + random.gauss(0, (hi - lo) * 0.15), lo, hi)
        if random.random() < 0.2:
            m['track_genre'] = np.random.choice(
                CLUSTER_TO_GENRES.get(self.target_cluster, ['pop']))
        return m

    def evolve(self) -> Dict:
        pop = self.create_population()
        t0 = time.time()
        gen, best_ind, best_fit = 0, None, -float('inf')
        while time.time() - t0 < self.max_time:
            scores = [self.calculate_fitness(i) for i in pop]
            idx = np.argmax(scores)
            if scores[idx] > best_fit:
                best_fit, best_ind = scores[idx], pop[idx].copy()
            elites = [pop[i].copy() for i in np.argsort(scores)[-self.elite_size:]]
            selected = self.selection(pop, scores)
            ng = elites.copy()
            while len(ng) < self.population_size:
                c1, c2 = self.crossover(*random.sample(selected, 2))
                ng.append(self.mutate(c1))
                if len(ng) < self.population_size:
                    ng.append(self.mutate(c2))
            pop, gen = ng, gen + 1
        return {
            'features': best_ind,
            'predicted_popularity': float(self.calculate_fitness(best_ind)),
            'cluster': int(self.predict_cluster(best_ind)),
            'cluster_name': CLUSTER_NAMES[self.predict_cluster(best_ind)],
            'generations': gen, 'elapsed_time': round(time.time() - t0, 2)
        }


def _parse_optimization_direction(direction: str, current_features: Dict) -> Dict:
    """将用户自然语言优化方向解析为 GA 约束"""
    dl = direction.lower().replace(' ', '')
    temp_ga = MusicGeneticAlgorithm(target_cluster=0)
    try:
        current_cluster = temp_ga.predict_cluster(current_features)
    except Exception:
        current_cluster = 6

    target_features = set()
    locked_features = {}
    preserve = any(kw in dl for kw in
                   ['保持风格', '不改风格', '原风格', '同类', '类似风格', '维持'])

    for kw, fn in DIRECTION_KEYWORD_MAP.items():
        if kw in dl and fn is not None:
            target_features.add(fn)

    all_audio = ['danceability', 'energy', 'key', 'loudness', 'mode',
                 'speechiness', 'acousticness', 'instrumentalness',
                 'liveness', 'valence', 'tempo', 'time_signature']

    parts = []
    if preserve or not target_features:
        parts.append(f"保持当前音乐风格大类（{CLUSTER_NAMES[current_cluster]}）")
    else:
        for f in all_audio:
            if f in current_features and f not in target_features:
                locked_features[f] = current_features[f]
        for f in target_features:
            parts.append(f"优化「{f}」")

    return {
        'locked_features': locked_features,
        'target_cluster': current_cluster,
        'interpretation': '；'.join(parts) if parts else '全局优化流行度',
    }


# ============================================================
#  LangChain 工具定义
# ============================================================

@tool
def query_database_tool(
    track_name: Optional[str] = None,
    artist: Optional[str] = None,
    genre: Optional[str] = None,
    min_popularity: Optional[float] = None,
    max_popularity: Optional[float] = None,
    min_danceability: Optional[float] = None,
    max_danceability: Optional[float] = None,
    min_energy: Optional[float] = None,
    max_energy: Optional[float] = None,
    min_valence: Optional[float] = None,
    max_valence: Optional[float] = None,
    min_tempo: Optional[float] = None,
    max_tempo: Optional[float] = None,
    limit: int = 10,
    sort_by: str = "popularity",
) -> dict:
    """搜索歌曲库。当用户提到歌手、歌曲名、流派，或请求推荐时，必须调用此工具。"""
    global spotify114k_df
    if spotify114k_df is None:
        return {"error": "歌曲库未加载"}

    df = spotify114k_df.copy()
    for field, col in [('track_name', 'track_name'), ('artist', 'artists'),
                        ('genre', 'track_genre')]:
        val = locals().get(field)
        if val:
            df = df[df[col].str.contains(str(val), case=False, na=False)]

    for field in ['popularity', 'danceability', 'energy', 'valence', 'tempo',
                  'instrumentalness', 'speechiness', 'acousticness', 'loudness']:
        lo = locals().get(f'min_{field}')
        hi = locals().get(f'max_{field}')
        if lo is not None and field in df.columns:
            df = df[df[field] >= lo]
        if hi is not None and field in df.columns:
            df = df[df[field] <= hi]

    if sort_by in df.columns:
        df = df.sort_values(sort_by, ascending=False)

    limit = min(50, max(1, limit))
    df = df.head(limit).copy()

    # 转换为前端 song_cards 格式
    songs = []
    for _, row in df.iterrows():
        songs.append({
            "title": str(row.get('track_name', '')),
            "artist": str(row.get('artists', '')),
            "genre": str(row.get('track_genre', '')),
            "popularity": int(row.get('popularity', 0)) if pd.notna(row.get('popularity')) else 0,
            "features": {
                "danceability": round(float(row.get('danceability', 0)), 4),
                "energy": round(float(row.get('energy', 0)), 4),
                "key": int(row.get('key', 0)),
                "loudness": round(float(row.get('loudness', 0)), 4),
                "mode": int(row.get('mode', 0)),
                "speechiness": round(float(row.get('speechiness', 0)), 4),
                "acousticness": round(float(row.get('acousticness', 0)), 4),
                "instrumentalness": round(float(row.get('instrumentalness', 0)), 4),
                "liveness": round(float(row.get('liveness', 0)), 4),
                "valence": round(float(row.get('valence', 0)), 4),
                "tempo": round(float(row.get('tempo', 0)), 4),
                "duration_ms": int(row.get('duration_ms', 0)),
            }
        })

    return {
        "matched_count": len(songs),
        "songs": songs
    }


@tool
def predict_popularity_tool(features: dict) -> dict:
    """预测给定音频特征的歌曲流行度(0-100)。features 需包含: danceability, energy,
    key, loudness, mode, speechiness, acousticness, instrumentalness, liveness,
    valence, tempo, duration_ms, time_signature。"""
    global clustering_model, xgboost_model, spotify_preprocessor
    feats = dict(features)
    if 'duration_min' not in feats and 'duration_ms' in feats:
        feats['duration_min'] = feats['duration_ms'] / 60000
    elif 'duration_min' not in feats:
        feats['duration_min'] = 3.5
    if 'track_genre' not in feats:
        feats['track_genre'] = 'unknown'

    temp_ga = MusicGeneticAlgorithm(target_cluster=0)
    cluster = temp_ga.predict_cluster(feats)
    popularity = None
    try:
        pop = temp_ga.calculate_fitness(feats)
        if pop > -500:
            popularity = round(float(pop), 2)
    except Exception:
        pass

    return {
        "cluster": int(cluster),
        "cluster_name": CLUSTER_NAMES.get(cluster, "Unknown"),
        "predicted_popularity": popularity,
    }


@tool
def run_ga_optimization_tool(features: dict, direction: str, runtime: int = 5) -> dict:
    """遗传算法搜索最优特征组合。features=当前歌曲13个音频特征；direction=优化方向
    （中文，如'让这首歌更有舞动感'）；runtime=运行秒数（默认5，最大10）。"""
    runtime = min(10, max(2, runtime))
    current = dict(features)
    if 'duration_min' not in current and 'duration_ms' in current:
        current['duration_min'] = current['duration_ms'] / 60000
    elif 'duration_min' not in current:
        current['duration_min'] = 3.5

    parsed = _parse_optimization_direction(direction, current)
    temp_ga = MusicGeneticAlgorithm(target_cluster=parsed['target_cluster'])
    before_pop = temp_ga.calculate_fitness(current)
    if before_pop < -500:
        before_pop = 0

    ga = MusicGeneticAlgorithm(parsed['target_cluster'], runtime, parsed['locked_features'])
    result = ga.evolve()
    after_pop = max(0, result['predicted_popularity'])

    changes = []
    for f in current:
        if f in result['features'] and f != 'track_genre':
            bv, av = current[f], result['features'][f]
            if abs(av - bv) > 0.001:
                changes.append({
                    "feature": f, "before": round(bv, 4),
                    "after": round(av, 4),
                    "change_pct": round((av - bv) / (abs(bv) + 0.001) * 100, 1),
                })

    return {
        "before_popularity": round(float(before_pop), 2),
        "after_popularity": round(float(after_pop), 2),
        "popularity_change": round(float(after_pop - before_pop), 2),
        "cluster_name": CLUSTER_NAMES.get(parsed['target_cluster'], "Unknown"),
        "generations": result['generations'],
        "optimization_time": round(result['elapsed_time'], 2),
        "key_changes": sorted(changes, key=lambda c: abs(c["change_pct"]), reverse=True)[:8],
        "direction_interpretation": parsed['interpretation'],
    }


@tool
def get_cluster_info_tool(cluster_id: int) -> dict:
    """查询音乐风格大类信息。0=经典原声人声, 1=喜剧, 2=高能器乐, 3=重型摇滚EDM,
    4=拉美现场, 5=极速激昂, 6=快乐律动舞曲, 7=静谧轻音乐。"""
    if 0 <= cluster_id <= 7:
        return {
            "cluster_id": cluster_id,
            "name": CLUSTER_NAMES[cluster_id],
            "description": CLUSTER_DESCRIPTIONS[cluster_id],
            "genres": CLUSTER_TO_GENRES.get(cluster_id, []),
        }
    return {"error": f"无效风格ID: {cluster_id}，有效范围 0-7"}


# ── 全局模型引用（由 app.py 注入） ──
clustering_model = None
clustering_scaler = None
xgboost_model = None
spotify_preprocessor = None
spotify114k_df = None

ALL_TOOLS = [query_database_tool, predict_popularity_tool,
             run_ga_optimization_tool, get_cluster_info_tool]


# ============================================================
#  Agent 工厂
# ============================================================

def create_agent(song_context: str = "") -> object:
    """创建 LangGraph ReAct agent 实例"""
    llm = ChatDeepSeek(
        model="deepseek-v4-flash",
        api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        temperature=0.7,
        max_tokens=2048,
        timeout=45,
    )

    # 将 song_context 注入系统提示词
    prompt = SYSTEM_PROMPT
    if song_context:
        prompt += f"\n\n用户当前正在分析的歌曲：{song_context}"

    return create_react_agent(
        model=llm,
        tools=ALL_TOOLS,
        prompt=SystemMessage(content=prompt),
    )


def chat(messages: list, song_context: str = "") -> dict:
    """
    执行一次 Agent 对话
    
    Args:
        messages: LangChain 消息列表 [HumanMessage, AIMessage, ...]
        song_context: 当前分析歌曲的上下文描述
    
    Returns:
        {"reply": str, "song_cards": list}
    """
    agent = create_agent(song_context)

    # 只保留最近 20 轮（40 条）以控制 token
    recent = messages[-40:] if len(messages) > 40 else messages

    result = agent.invoke({"messages": recent})

    # 提取最后一条 AI 回复
    reply = ""
    for msg in reversed(result["messages"]):
        if hasattr(msg, "content") and msg.type == "ai":
            reply = msg.content
            break

    # 从工具调用结果中提取 song_cards
    song_cards = []
    for msg in result["messages"]:
        if hasattr(msg, "name") and msg.name == "query_database_tool":
            try:
                import json as _json
                data = _json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                if isinstance(data, dict) and "songs" in data:
                    for i, s in enumerate(data["songs"]):
                        song_cards.append({
                            "id": f"db_{len(song_cards)}",
                            "title": s.get("title", ""),
                            "artist": s.get("artist", ""),
                            "genre": s.get("genre", ""),
                            "popularity": s.get("popularity", 0),
                            "features": s.get("features", {}),
                        })
            except Exception:
                pass

    return {"reply": reply, "song_cards": song_cards[:20]}


# ============================================================
#  侧边栏"解释模式" Agent — 不提供数据库搜索工具
# ============================================================

EXPLAIN_SYSTEM_PROMPT = """你是AI音乐助手，专注于解释音乐概念和讨论歌曲特征。你**没有**歌曲搜索功能。

## 你的能力
- 解释音乐术语、流派、音频特征的含义
- 结合当前歌曲的具体特征数值进行讨论
- 用通俗易懂的语言帮助用户理解音乐

## 语言风格
- 像朋友聊天一样自然，用中文
- 禁止使用"数据库""系统""后台"等术语
- 禁止生成链接或 HTML 代码
- 回答简洁，200字以内为宜

## 回答要求
- 面向普通音乐爱好者，生动、通俗
- 结合用户选中的文字和当前歌曲特征来解释
- 如果用户问的是概念，给出定义+生活化的例子"""

EXPLAIN_TOOLS = [predict_popularity_tool, get_cluster_info_tool]


def create_explain_agent(song_context: str = "") -> object:
    """创建无数据库工具的侧边栏 Agent"""
    llm = ChatDeepSeek(
        model="deepseek-v4-flash",
        api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        temperature=0.7,
        max_tokens=1024,
        timeout=30,
    )
    prompt = EXPLAIN_SYSTEM_PROMPT
    if song_context:
        prompt += f"\n\n用户当前正在分析的歌曲：{song_context}"

    return create_react_agent(
        model=llm,
        tools=EXPLAIN_TOOLS,
        prompt=SystemMessage(content=prompt),
    )


def chat_explain(messages: list, song_context: str = "") -> dict:
    """侧边栏解释模式对话（无 query_database 工具）"""
    agent = create_explain_agent(song_context)
    recent = messages[-20:] if len(messages) > 20 else messages
    result = agent.invoke({"messages": recent})
    reply = ""
    for msg in reversed(result["messages"]):
        if hasattr(msg, "content") and msg.type == "ai":
            reply = msg.content
            break
    return {"reply": reply, "song_cards": []}
