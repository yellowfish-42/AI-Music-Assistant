"""
AI音乐助手 - Flask 后端服务
路由: / (主页)  +  /api/ai-chat-agent (LangGraph Agent)
模型从 ../music_generator_system/ 加载
Agent 逻辑在 agent.py 中维护
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import numpy as np
import pandas as pd
import os
import sys

# 支持从 .env 文件加载环境变量（含 DEEPSEEK_API_KEY）
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ── 路径配置 ─────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 模型与数据集随仓库一起分发，直接从项目根目录加载
MODEL_DIR = BASE_DIR
CSV_PATH = os.path.join(BASE_DIR, 'spotify114000.csv')

app = Flask(__name__)
CORS(app)

# ── DeepSeek API Key ────────────────────────────────────
# 从环境变量读取，切勿将真实 Key 硬编码进代码或提交到仓库
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', '')


# ============================================================
#  模型加载
# ============================================================

def load_models():
    """加载 K-Prototypes / XGBoost / 预处理器，注入到 agent 模块"""
    import agent
    import joblib

    # 1. K-Prototypes 聚类模型
    path = os.path.join(MODEL_DIR, 'kproto_clustering_model.pkl')
    if os.path.exists(path):
        try:
            artifacts = joblib.load(path)
            agent.clustering_model = artifacts.get('model')
            agent.clustering_scaler = artifacts.get('scaler')
            print("[OK] K-Prototypes 聚类模型加载成功")
        except Exception as e:
            print(f"[ERR] 聚类模型加载失败: {e}")
    else:
        print("[WARN] 未找到 kproto_clustering_model.pkl")

    # 2. XGBoost 预测模型
    path = os.path.join(MODEL_DIR, 'xgboost_spotify_best_model.pkl')
    if os.path.exists(path):
        try:
            agent.xgboost_model = joblib.load(path)
            print("[OK] XGBoost 模型加载成功 (R^2=0.4767)")
        except Exception as e:
            print(f"[ERR] XGBoost 加载失败: {e}")
    else:
        print("[WARN] 未找到 xgboost_spotify_best_model.pkl")

    # 3. 数据预处理器
    path = os.path.join(MODEL_DIR, 'spotify_preprocessor.pkl')
    if os.path.exists(path):
        try:
            agent.spotify_preprocessor = joblib.load(path)
            print("[OK] 预处理器加载成功")
        except Exception as e:
            print(f"[ERR] 预处理器加载失败: {e}")
    else:
        print("[WARN] 未找到 spotify_preprocessor.pkl")


def load_spotify_database():
    """加载 Spotify 歌曲数据集"""
    import agent
    if os.path.exists(CSV_PATH):
        agent.spotify114k_df = pd.read_csv(CSV_PATH)
        print(f"[OK] Spotify 歌曲库 — {len(agent.spotify114k_df)} 首")
    else:
        print("[WARN] 未找到 spotify114000.csv")


# ============================================================
#  API 路由
# ============================================================

@app.route('/')
def index():
    """主页"""
    return send_file(os.path.join(BASE_DIR, 'index.html'))


@app.route('/api/ai-chat-agent', methods=['POST'])
def ai_chat_agent():
    """
    AI 对话代理 — 委托给 LangGraph agent.py
    
    前端发送: { messages: [{role, content}, ...], song_features?, song_context? }
    返回: { success, reply, song_cards? }
    """
    import agent
    from langchain_core.messages import HumanMessage, AIMessage

    api_key = DEEPSEEK_API_KEY
    if not api_key:
        return jsonify({
            'success': False,
            'error': '后端未配置 DEEPSEEK_API_KEY 环境变量'
        }), 503

    try:
        data = request.json
        raw_messages = data.get('messages', [])
        song_features = data.get('song_features')
        song_context = data.get('song_context', '')

        if not raw_messages:
            return jsonify({'success': False, 'error': '缺少对话消息'}), 400

        # 将前端 messages 转换为 LangChain 格式
        lc_messages = []
        for m in raw_messages:
            role = m.get('role', 'user')
            content = m.get('content', '')
            if role == 'user':
                lc_messages.append(HumanMessage(content=content))
            elif role == 'assistant':
                lc_messages.append(AIMessage(content=content))

        # 委托给 LangGraph Agent
        result = agent.chat(lc_messages, song_context)

        return jsonify({
            'success': True,
            'reply': result['reply'],
            'song_cards': result.get('song_cards', []),
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'Agent 错误: {str(e)}'
        }), 500


@app.route('/api/ai-chat-explain', methods=['POST'])
def ai_chat_explain():
    """侧边栏 AI 解释 — 无数据库搜索工具，仅解释+讨论"""
    import agent
    from langchain_core.messages import HumanMessage, AIMessage

    try:
        data = request.json or {}
        raw_messages = data.get('messages', [])
        song_context = data.get('song_context', '')

        lc_messages = []
        for m in raw_messages:
            if m.get('role') == 'user':
                lc_messages.append(HumanMessage(content=m.get('content', '')))
            elif m.get('role') == 'assistant':
                lc_messages.append(AIMessage(content=m.get('content', '')))

        result = agent.chat_explain(lc_messages, song_context)
        return jsonify({'success': True, 'reply': result['reply'], 'song_cards': []})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/optimize', methods=['POST'])
def optimize_song():
    """
    GA 量化优化 — 使用真实 XGBoost 模型预测流行度
    
    请求: { features, direction, duration }
    返回: { optimized_features, optimized_popularity, popularity_delta, changes }
    """
    import agent
    import math

    try:
        data = request.json or {}
        features = data.get('features', {})
        direction = data.get('direction', '最大化流行度')
        max_time = min(10, max(2, data.get('duration', 5)))

        if not features:
            return jsonify({'error': '缺少特征数据'}), 400

        # 确保 duration_min 存在 + 补全 GA 需要的特征默认值
        feats = dict(features)
        feats.setdefault('key', 0)
        feats.setdefault('mode', 1)
        feats.setdefault('time_signature', 4)
        feats.setdefault('track_genre', 'pop')
        if 'duration_min' not in feats and 'duration_ms' in feats:
            feats['duration_min'] = feats['duration_ms'] / 60000
        elif 'duration_min' not in feats:
            feats['duration_min'] = 3.5

        # 解析方向 → 锁定不需要调整的特征
        parsed = agent._parse_optimization_direction(direction, feats)

        # 强制锁定 duration_min
        parsed['locked_features']['duration_min'] = feats.get('duration_min', 3.5)

        # 使用歌曲实际流行度作为基准（前端传入）
        before_pop = float(data.get('original_popularity', 0))
        if before_pop <= 0:
            # fallback: XGBoost 预测
            try:
                dur = feats.get('duration_min', 3.5)
                g = feats.get('track_genre', 'pop')
                df = pd.DataFrame([{
                    'danceability': feats.get('danceability', 0), 'energy': feats.get('energy', 0),
                    'key': feats.get('key', 0), 'loudness': feats.get('loudness', 0),
                    'mode': feats.get('mode', 0), 'speechiness': feats.get('speechiness', 0),
                    'acousticness': feats.get('acousticness', 0), 'instrumentalness': feats.get('instrumentalness', 0),
                    'liveness': feats.get('liveness', 0), 'valence': feats.get('valence', 0),
                    'tempo': feats.get('tempo', 0), 'duration_ms': dur * 60000,
                    'time_signature': feats.get('time_signature', 4), 'explicit': feats.get('explicit', 0),
                    'track_genre': g
                }])
                processed = agent.spotify_preprocessor.transform(df)
                before_pop = agent.xgboost_model.predict(processed)[0]
            except Exception:
                before_pop = 0

        # 运行 GA（使用 XGBoost 预测）
        ga = agent.MusicGeneticAlgorithm(
            target_cluster=parsed['target_cluster'],
            max_time=max_time,
            locked_features=parsed['locked_features']
        )
        result = ga.evolve()
        after_pop = max(0, result['predicted_popularity'])
        after_pop = min(100, after_pop)

        # 最大化流行度时，如果未找到更优方案则返回空
        if after_pop <= before_pop:
            print(f"[optimize] 未找到更优方案 pop: {round(before_pop,1)} -> {round(after_pop,1)}")
            return jsonify({
                'optimized_features': None,
                'optimized_popularity': round(float(before_pop), 1),
                'popularity_delta': 0,
                'changes': [],
                'generations': result['generations'],
                'source': 'xgboost_ga',
                'no_improvement': True,
            })

        # 计算变化
        changes = []
        opt_keys = ['danceability', 'energy', 'loudness', 'speechiness',
                     'acousticness', 'instrumentalness', 'liveness', 'valence', 'tempo']
        for k in opt_keys:
            bv = feats.get(k, 0)
            av = result['features'].get(k, bv)
            if abs(av - bv) > 0.001:
                changes.append({
                    'key': k,
                    'before': round(bv, 4),
                    'after': round(av, 4),
                    'delta': round(av - bv, 4),
                })

        print(f"[optimize] {direction} | pop: {round(before_pop,1)} -> {round(after_pop,1)} | {len(changes)} changes | {result['generations']} gens")

        return jsonify({
            'optimized_features': {k: round(v, 4) if isinstance(v, float) else v
                                   for k, v in result['features'].items()},
            'optimized_popularity': round(float(after_pop), 1),
            'popularity_delta': round(float(after_pop - before_pop), 1),
            'changes': changes,
            'generations': result['generations'],
            'source': 'xgboost_ga',
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/chat-proxy', methods=['POST'])
def chat_proxy():
    """通用 DeepSeek 代理 — 前端所有 LLM 直连调用统一走后端，API Key 只存于后端环境变量"""
    import requests as req
    api_key = DEEPSEEK_API_KEY
    if not api_key:
        return jsonify({'error': '后端未配置 DEEPSEEK_API_KEY 环境变量'}), 503
    try:
        data = request.json or {}
        payload = {
            'model': data.get('model', 'deepseek-v4-flash'),
            'messages': data.get('messages', []),
            'temperature': data.get('temperature', 0.7),
            'max_tokens': data.get('max_tokens', 1024),
        }
        if data.get('top_p') is not None:
            payload['top_p'] = data['top_p']
        resp = req.post(
            'https://api.deepseek.com/v1/chat/completions',
            headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {api_key}'},
            json=payload,
            timeout=60,
        )
        return resp.json(), resp.status_code
    except Exception as e:
        return jsonify({'error': f'代理调用失败: {str(e)}'}), 502


@app.route('/api/analyze-song', methods=['POST'])
def analyze_song():
    """
    歌曲深度分析 — 双路并行（分析+百科），建议串行生成
    
    接收 DeepSeek 请求格式，返回相同格式。
    流程: 分析 ∥ 百科 → 学习/改进建议
    """
    import requests as req
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import json as _json
    import re

    api_key = DEEPSEEK_API_KEY
    if not api_key:
        return _empty_analysis_response('API Key 未配置')

    try:
        data = request.json or {}
        user_prompt = ''
        for m in data.get('messages', []):
            if m.get('role') == 'user':
                user_prompt = m.get('content', '')
                break

        if not user_prompt:
            return _empty_analysis_response('无输入')

        # ── 提取歌曲元信息 ──
        title = re.search(r'歌名[：:]\s*(.+?)(?:\n|$)', user_prompt)
        artist = re.search(r'艺术家[：:]\s*(.+?)(?:\n|$)', user_prompt)
        genre = re.search(r'风格[：:]\s*(.+?)(?:\n|$)', user_prompt)
        popularity = re.search(r'流行度[：:]\s*(\d+)', user_prompt)

        title = title.group(1).strip() if title else '这首歌'
        artist = artist.group(1).strip() if artist else ''
        genre = genre.group(1).strip() if genre else '未知风格'
        popularity = int(popularity.group(1)) if popularity else 50

        print(f"[analyze-song] {title} | {artist} | {genre} | pop={popularity}")

        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}',
        }

        # ── 任务1: 特征分析 prompt ──
        analysis_prompt = f"""详细分析歌曲「{title}」{(' - ' + artist) if artist else ''}（{genre}，Spotify流行度{popularity}/100）。面向普通音乐爱好者，用通俗生动的语言解释。

{user_prompt.split('特征定义速查')[0] if '特征定义速查' in user_prompt else user_prompt[:2000]}

只输出 JSON（不含markdown标记，必须包含所有字段）：
{{"analysis":{{
  "verdict":"一句话定性总结，点出最突出的特点和流行度水平",
  "summary":"<p>段1: 概述这首歌给人的第一听感（结合BPM、调式、能量等），用<strong>包裹关键数据</strong>。</p><p>段2: 深入分析2-3个最突出的特征（如舞动感为什么这么高/低，它意味着什么），每项结合具体数值解释。</p><p>段3: 综合评价——这些特征的组合为什么让这首歌达到当前的流行度，它做对了什么（或可以改进什么）。</p>",
  "factors":[{{"label":"具体因素描述（如：舞动感0.79极高，说明节奏经过精密编排，非常适合跳舞）","type":"positive"}},{{"label":"另一因素","type":"negative或neutral"}},{{"label":"第三个因素","type":"positive|negative|neutral"}}],
  "learnTitle":"{'从这首歌可以学到什么？' if popularity>=60 else ''}",
  "learnItems":{'["具体可操作的知识点1（结合特征数值）","知识点2","知识点3"]' if popularity>=60 else '[]'},
  "improveTitle":"{'可以考虑提升的方向' if popularity<60 else ''}",
  "improveItems":{'["具体建议1","建议2"]' if popularity<60 else '[]'}
}}}}"""

        # ── 任务2: 百科 prompt ──
        encyclopedia_prompt = f"""为「{genre}」风格写一篇详细的音乐百科（面向普通音乐爱好者，生动有趣）。

只输出 JSON（不含markdown标记）：
{{"encyclopedia":{{
  "title":"音乐百科：{genre}",
  "sections":[
    {{"heading":"起源与历史","body":"150字左右，像讲故事一样：什么时候、在哪里诞生的？有什么有趣的历史故事或文化背景？提到关键的转折点。"}},
    {{"heading":"听起来是什么感觉","body":"150字左右，用生活化的比喻描述这种风格的音色特征、节奏特点、情绪氛围。避免乐理术语，多用'感觉就像...'这样的表达。"}},
    {{"heading":"代表人物与作品","body":"列出4-5位最有代表性的艺术家，每人用一句话介绍其风格特点，并附一首代表作（格式：艺术家 - 代表作）。"}},
    {{"heading":"为什么值得听","body":"100字左右，说明这种风格独特的情感价值和文化意义，鼓励读者去聆听和探索。"}}
  ]
}}}}"""

        def call_llm(prompt, max_tokens=1024, label=''):
            """安全的 LLM 调用，JSON 解析失败时返回空 dict"""
            try:
                resp = req.post(
                    'https://api.deepseek.com/v1/chat/completions',
                    headers=headers,
                    json={
                        'model': 'deepseek-v4-flash',
                        'messages': [
                            {'role': 'system', 'content': '你是音乐数据分析师。只输出合法JSON，不含markdown标记。中文回答。'},
                            {'role': 'user', 'content': prompt},
                        ],
                        'temperature': 0.7,
                        'max_tokens': max_tokens,
                    },
                    timeout=30,
                )
                resp.raise_for_status()
                content = resp.json()['choices'][0]['message']['content']
                content = content.replace('```json', '').replace('```', '').strip()
                try:
                    return _json.loads(content)
                except _json.JSONDecodeError as je:
                    # LLM 可能输出含控制字符的 JSON，尝试宽松解析
                    try:
                        # 替换未转义的字面换行符为 \\n
                        import re
                        fixed = re.sub(r'(?<!\\)\n(?!\s*[\]"}])', '\\n', content)
                        fixed = re.sub(r'(?<!\\)\t', '\\t', fixed)
                        return _json.loads(fixed)
                    except Exception:
                        print(f"  [{label}] JSON解析失败: {je}, content前200字: {content[:200]}")
                        return {}
            except Exception as e:
                print(f"  [{label}] LLM调用失败: {e}")
                return {}

        # ── 并行执行 ──
        results = {}
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = {
                executor.submit(call_llm, analysis_prompt, 2048, 'analysis'): 'analysis',
                executor.submit(call_llm, encyclopedia_prompt, 1536, 'encyclopedia'): 'encyclopedia',
            }
            for future in as_completed(futures):
                key = futures[future]
                try:
                    results[key] = future.result(timeout=35)
                    print(f"  [{key}] 完成")
                except Exception as e:
                    print(f"  [{key}] 失败: {e}")
                    results[key] = {}

        merged = {}
        merged.update(results.get('analysis', {}))
        merged.update(results.get('encyclopedia', {}))

        print(f"[analyze-song] 完成, merged keys: {list(merged.keys())}")
        return jsonify({
            'choices': [{'message': {'content': _json.dumps(merged, ensure_ascii=False)}}]
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return _empty_analysis_response(str(e)[:200])


def _empty_analysis_response(reason=''):
    """返回空分析结果的辅助函数"""
    import json as _json
    return jsonify({
        'choices': [{'message': {'content': _json.dumps({
            'analysis': {
                'verdict': f'分析暂不可用{": " + reason if reason else ""}',
                'summary': '', 'factors': [],
                'learnTitle': None, 'learnItems': [],
                'improveTitle': None, 'improveItems': []
            },
            'encyclopedia': {'title': '', 'sections': []}
        }, ensure_ascii=False)}}]
    })


# ============================================================
#  启动入口
# ============================================================

if __name__ == '__main__':
    import agent
    import socket

    # 获取局域网 IP
    lan_ip = '127.0.0.1'
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('10.255.255.255', 1))
        lan_ip = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    print("=" * 60)
    print(">> AI音乐助手 启动中...")
    print(f"  [cwd] {BASE_DIR}")
    print(f"  [models] {MODEL_DIR}")
    print(f"  [agent] LangGraph (agent.py)")
    print("=" * 60)

    load_models()
    load_spotify_database()

    has_api_key = bool(DEEPSEEK_API_KEY)
    all_ok = all([agent.clustering_model, agent.xgboost_model, agent.spotify_preprocessor])

    print(f"\n[status]")
    print(f"   聚类模型: {'[OK]' if agent.clustering_model else '[MISS]'}")
    print(f"   XGBoost:  {'[OK]' if agent.xgboost_model else '[MISS]'}")
    print(f"   预处理器: {'[OK]' if agent.spotify_preprocessor else '[MISS]'}")
    print(f"   歌曲库:   {'[OK]' if agent.spotify114k_df is not None else '[MISS]'}")
    print(f"   API Key:  {'[OK]' if has_api_key else '[WARN] 未设置'}")

    if all_ok:
        print(f"\n[OK] 全部就绪，LangGraph Agent 可用")
    else:
        print(f"\n[WARN] 部分模型缺失，工具调用受限")

    print(f"\n  本机访问: http://localhost:5000")
    if lan_ip != '127.0.0.1':
        print(f"  局域网访问: http://{lan_ip}:5000")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
