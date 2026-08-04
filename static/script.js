// ==================== 全局变量 ====================
let currentResult = null;
let lockedFeatures = {};
const API_BASE = '';

function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

// ==================== 特征定义 ====================
const FEATURE_DEFINITIONS = {
    'danceability':       { name: '可舞性',   description: '描述音乐适合跳舞的程度，基于节奏稳定性、节拍强度等',                 range: [0, 1],     step: 0.01, default: 0.5,  isInteger: false },
    'energy':             { name: '能量',     description: '音乐的强度和活跃度，高能量音乐通常快速、响亮、嘈杂',                 range: [0, 1],     step: 0.01, default: 0.5,  isInteger: false },
    'loudness':           { name: '响度',     description: '音乐的整体音量(dB)，通常在-60到0之间',                               range: [-60, 0],   step: 0.5,  default: -10, isInteger: false },
    'speechiness':        { name: '语言性',   description: '检测音轨中语言内容的比例，接近1表示像播客或有声书',                   range: [0, 1],     step: 0.01, default: 0.05, isInteger: false },
    'acousticness':       { name: '原声性',   description: '音乐是否为原声乐器演奏，1.0表示高度确信为原声',                       range: [0, 1],     step: 0.01, default: 0.5,  isInteger: false },
    'instrumentalness':   { name: '器乐性',   description: '预测音轨是否不含人声，接近1表示纯器乐',                               range: [0, 1],     step: 0.01, default: 0,    isInteger: false },
    'liveness':           { name: '现场感',   description: '检测录音中是否有观众，高值表示现场演出的可能性大',                     range: [0, 1],     step: 0.01, default: 0.2,  isInteger: false },
    'valence':            { name: '情感价',   description: '音乐的积极程度，高值表示快乐/欢快，低值表示悲伤/愤怒',                  range: [0, 1],     step: 0.01, default: 0.5,  isInteger: false },
    'tempo':              { name: '节奏(BPM)', description: '音乐的速度，以每分钟节拍数(BPM)表示',                                 range: [50, 200],  step: 1,    default: 120, isInteger: true  },
    'key':                { name: '调性',     description: '音乐的音调，0=C, 1=C#, 2=D... 11=B',                                   range: [0, 11],    step: 1,    default: 0,   isInteger: true  },
    'mode':               { name: '调式',     description: '大调(1)或小调(0)，影响音乐的明暗色彩',                                  range: [0, 1],     step: 1,    default: 1,   isInteger: true  },
    'time_signature':     { name: '节拍',     description: '每小节的拍数，通常是3-7，最常见是4/4拍',                                range: [3, 7],     step: 1,    default: 4,   isInteger: true  },
    'artist_popularity':  { name: '艺术家流行度', description: '艺术家的流行度评分(0-100)，0表示未知艺术家',                       range: [0, 100],            step: 1,     default: 0,    isInteger: true  },
    'artist_followers':   { name: '艺术家粉丝量', description: '艺术家的粉丝数量，0表示无粉丝或未知',                               range: [0, 100000000],      step: 10000, default: 0,    isInteger: true  },
    'duration_min':       { name: '歌曲时长(分钟)', description: '歌曲的总时长，单位为分钟(GA搜索范围: 1-5分钟)',                   range: [1.0, 5.0],          step: 0.1,   default: 3.5,  isInteger: false },
    'track_name_length':  { name: '歌曲名长度', description: '推荐的歌曲名称字符长度',                                              range: [1, 100],            step: 1,     default: 20,   isInteger: true  },
    'album_total_tracks': { name: '专辑曲目数', description: '专辑中的总曲目数量',                                                  range: [1, 100],            step: 1,     default: 1,    isInteger: true  },
    'track_number':       { name: '音轨编号',   description: '该曲目在专辑中的位置编号',                                            range: [1, 100],            step: 1,     default: 1,    isInteger: true  }
};

// ==================== 初始化 ====================
document.addEventListener('DOMContentLoaded', function() {
    if (typeof Chart === 'undefined') {
        console.warn('Chart.js not loaded. Radar chart will be unavailable.');
    }
    loadStyles();
    setupEventListeners();
    initializeFeatureLockPanel();
    initModeTabs();
    initFeaturesToggle();
});

// ==================== 加载音乐风格 ====================
async function loadStyles() {
    try {
        var response = await fetch(API_BASE + '/api/styles');
        var styles = await response.json();
        var select = document.getElementById('styleSelect');
        select.innerHTML = '<option value="">-- 请选择音乐风格 --</option>';
        styles.forEach(function(style) {
            var option = document.createElement('option');
            option.value = style.id;
            option.textContent = style.name;
            option.dataset.description = style.description || '';
            select.appendChild(option);
        });
        setupStyleTooltip(select, styles);
    } catch (error) {
        showToast('加载风格列表失败', 'error');
        console.error(error);
    }
}

function setupStyleTooltip(selectElement, styles) {
    var tooltip = document.getElementById('styleTooltip');
    var styleMap = {};
    styles.forEach(function(style) { styleMap[style.id] = style; });

    selectElement.addEventListener('mousemove', function() {
        var selectedOption = selectElement.options[selectElement.selectedIndex];
        if (selectedOption && selectedOption.value !== '') {
            var styleId = parseInt(selectedOption.value);
            var style = styleMap[styleId];
            if (style && style.description) {
                tooltip.innerHTML = '<span class="tooltip-title">' + style.name + '</span><span class="tooltip-content">' + style.description + '</span>';
                tooltip.classList.remove('hidden');
                tooltip.classList.add('show');
            }
        }
    });
    selectElement.addEventListener('mouseleave', function() {
        tooltip.classList.remove('show');
        setTimeout(function() { if (!tooltip.classList.contains('show')) tooltip.classList.add('hidden'); }, 300);
    });
    selectElement.addEventListener('change', function() {
        tooltip.classList.remove('show');
        tooltip.classList.add('hidden');
    });
}

// ==================== 事件监听 ====================
function setupEventListeners() {
    var runtimeSlider = document.getElementById('runtimeSlider');
    runtimeSlider.addEventListener('input', function() {
        document.getElementById('runtimeValue').textContent = this.value + ' 秒';
    });

    var artistPopSlider = document.getElementById('artistPopularity');
    if (artistPopSlider) {
        artistPopSlider.addEventListener('input', function() {
            document.getElementById('artistPopularityValue').textContent = this.value;
        });
    }

    document.getElementById('styleSelect').addEventListener('change', function() {
        var tooltip = document.getElementById('styleTooltip');
        tooltip.classList.remove('show');
        tooltip.classList.add('hidden');
    });

    document.getElementById('toggleFeatureLock').addEventListener('click', toggleFeatureLockPanel);
    document.getElementById('generateBtn').addEventListener('click', generateMusic);
    document.getElementById('copyPromptBtn').addEventListener('click', copyPrompt);
    document.getElementById('generateAiPromptBtn').addEventListener('click', generateAiPrompt);
    document.getElementById('exportJsonBtn').addEventListener('click', exportJson);
    document.getElementById('regenerateBtn').addEventListener('click', generateMusic);
    document.getElementById('predictArtistBtn').addEventListener('click', predictArtistPopularity);

    initLandingPage();
}

// ==================== 欢迎页面 ====================
function initLandingPage() {
    var landingPage = document.getElementById('landingPage');
    var mainApp = document.getElementById('mainApp');
    var startBtn = document.getElementById('startBtn');
    var hasVisited = sessionStorage.getItem('hasVisited');

    if (hasVisited) {
        landingPage.style.display = 'none';
        mainApp.classList.remove('main-app');
        mainApp.classList.add('main-app-active');
    } else {
        mainApp.style.display = 'none';
    }

    startBtn.addEventListener('click', startApplication);
}

function startApplication() {
    var landingPage = document.getElementById('landingPage');
    var mainApp = document.getElementById('mainApp');
    sessionStorage.setItem('hasVisited', 'true');
    landingPage.classList.add('fade-exit');
    setTimeout(function() {
        landingPage.style.display = 'none';
        mainApp.style.display = 'flex';
        mainApp.classList.remove('main-app');
        mainApp.classList.add('main-app-active');
        mainApp.classList.add('fade-enter');
        setTimeout(function() {
            landingPage.classList.remove('fade-exit');
            mainApp.classList.remove('fade-enter');
        }, 600);
    }, 500);
}

// ==================== 初始化特征锁定面板 (Toggle Switch 版本) ====================
function initializeFeatureLockPanel() {
    var panel = document.getElementById('featureLockPanel');
    panel.innerHTML = '';

    var musicOnlyFeatures = [
        'danceability', 'energy', 'loudness', 'speechiness',
        'acousticness', 'instrumentalness', 'liveness', 'valence',
        'tempo', 'key', 'mode', 'time_signature', 'duration_min'
    ];

    Object.entries(FEATURE_DEFINITIONS)
        .filter(function(entry) { return musicOnlyFeatures.includes(entry[0]); })
        .forEach(function(entry) {
            var featureKey = entry[0];
            var featureInfo = entry[1];
            var defaultValue = featureInfo.default;

            var item = document.createElement('div');
            item.className = 'feature-lock-row';
            item.id = 'lock-item-' + featureKey;

            item.innerHTML =
                '<label class="feature-row-label" data-tooltip="' + featureInfo.description + '">' + featureInfo.name + '</label>' +
                '<div class="feature-row-slider">' +
                    '<input type="range" id="slider-' + featureKey + '" class="feature-slider" ' +
                        'min="' + featureInfo.range[0] + '" max="' + featureInfo.range[1] + '" ' +
                        'step="' + featureInfo.step + '" value="' + defaultValue + '" disabled ' +
                        'aria-label="' + featureInfo.name + ' 数值">' +
                '</div>' +
                '<span class="feature-row-value" id="value-' + featureKey + '">' + defaultValue + '</span>' +
                '<label class="feature-lock-toggle" for="lock-cb-' + featureKey + '" aria-label="锁定 ' + featureInfo.name + '">' +
                    '<input type="checkbox" id="lock-cb-' + featureKey + '" onchange="toggleFeatureLock(\'' + featureKey + '\', this.checked)">' +
                    '<span class="toggle-slider"></span>' +
                '</label>';

            panel.appendChild(item);

            var slider = item.querySelector('#slider-' + featureKey);
            var valueDisplay = item.querySelector('#value-' + featureKey);

            slider.addEventListener('input', function() {
                var value = parseFloat(this.value);
                if (featureInfo.isInteger || featureKey === 'key' || featureKey === 'mode' || featureKey === 'time_signature') {
                    value = Math.round(value);
                    valueDisplay.textContent = value;
                } else {
                    valueDisplay.textContent = value.toFixed(2);
                }
                updateLockedFeatureValue(featureKey, value);
            });
        });
}

// ==================== 切换特征锁定面板 ====================
function toggleFeatureLockPanel() {
    var panel = document.getElementById('featureLockPanel');
    var button = document.getElementById('toggleFeatureLock');
    if (panel.classList.contains('hidden')) {
        panel.classList.remove('hidden');
        button.textContent = '收起特征设置';
    } else {
        panel.classList.add('hidden');
        button.textContent = '展开特征设置';
    }
}

// ==================== 切换单个特征锁定 (Toggle Switch 版本) ====================
function toggleFeatureLock(featureKey, isChecked) {
    var slider = document.getElementById('slider-' + featureKey);
    var item = document.getElementById('lock-item-' + featureKey);
    var checkbox = document.getElementById('lock-cb-' + featureKey);

    if (!isChecked) {
        // 解锁
        slider.disabled = true;
        item.classList.remove('locked');
        delete lockedFeatures[featureKey];
    } else {
        // 锁定
        slider.disabled = false;
        item.classList.add('locked');
        var value = parseFloat(slider.value);
        lockedFeatures[featureKey] = value;
    }
}

// ==================== 更新锁定特征值 ====================
function updateLockedFeatureValue(featureKey, value) {
    if (lockedFeatures.hasOwnProperty(featureKey)) {
        lockedFeatures[featureKey] = value;
    }
}

// ==================== 生成音乐 ====================
async function generateMusic() {
    var styleId = parseInt(document.getElementById('styleSelect').value);
    var runtime = parseFloat(document.getElementById('runtimeSlider').value);

    if (isNaN(styleId)) {
        showToast('请先选择音乐风格', 'error');
        return;
    }

    var generateBtn = document.getElementById('generateBtn');
    generateBtn.disabled = true;
    generateBtn.textContent = '正在生成...';

    document.getElementById('emptyState').classList.add('hidden');
    document.getElementById('resultContent').classList.add('hidden');
    document.getElementById('skeletonLoader').classList.remove('hidden');

    var progressSection = document.getElementById('progressSection');
    var progressText = document.getElementById('progressText');
    progressSection.classList.remove('hidden');
    progressText.textContent = '正在初始化遗传算法...';

    var progress = 0;
    var progressInterval = setInterval(function() {
        progress += (100 / runtime / 10);
        if (progress > 95) progress = 95;
        var messages = [
            '正在初始化种群...',
            '正在优化特征组合...',
            '正在评估适应度...',
            '正在进化迭代中...',
            '即将完成...'
        ];
        var msgIndex = Math.min(Math.floor(progress / 20), messages.length - 1);
        progressText.textContent = messages[msgIndex];
    }, 100);

    try {
        var response = await fetch(API_BASE + '/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                style_id: styleId,
                runtime: runtime,
                locked_features: lockedFeatures
            })
        });

        var result = await response.json();
        clearInterval(progressInterval);
        progressText.textContent = '生成完成!';

        if (result.success) {
            currentResult = result.data;
            setTimeout(function() {
                document.getElementById('skeletonLoader').classList.add('hidden');
                displayResult(result.data);
            }, 500);
            showToast('音乐特征生成成功!', 'success');
        } else {
            throw new Error(result.error || '生成失败');
        }
    } catch (error) {
        clearInterval(progressInterval);
        document.getElementById('skeletonLoader').classList.add('hidden');
        document.getElementById('emptyState').classList.remove('hidden');
        showToast('生成失败: ' + error.message, 'error');
        console.error(error);
    } finally {
        generateBtn.disabled = false;
        generateBtn.textContent = '开始生成';
        setTimeout(function() {
            progressSection.classList.add('hidden');
        }, 2000);
    }
}

// ==================== 展示结果 ====================
var radarChart = null;

function displayResult(data) {
    document.getElementById('emptyState').classList.add('hidden');
    document.getElementById('skeletonLoader').classList.add('hidden');
    document.getElementById('resultContent').classList.remove('hidden');

    updateCircularProgress(data.predicted_popularity);

    // 流派
    var genreElement = document.getElementById('genreValue');
    if (genreElement) {
        var trackGenre = data.track_genre || (data.features && data.features.track_genre) || 'unknown';
        var formattedGenre = trackGenre.split('-').map(function(w) { return w.charAt(0).toUpperCase() + w.slice(1); }).join(' ');
        genreElement.textContent = formattedGenre;
    }

    // BPM
    var bpmValue = data.features && data.features.tempo ? Math.round(data.features.tempo) : '--';
    document.getElementById('bpmValue').textContent = bpmValue;

    // 雷达图
    if (typeof Chart !== 'undefined') {
        createRadarChart(data.features);
        document.getElementById('radarChartContainer').classList.remove('hidden');
        document.getElementById('fallbackVisualization').classList.add('hidden');
    } else {
        createFallbackVisualization(data.features);
        document.getElementById('radarChartContainer').classList.add('hidden');
        document.getElementById('fallbackVisualization').classList.remove('hidden');
    }

    // 特征详情
    var featuresGrid = document.getElementById('featuresGrid');
    featuresGrid.innerHTML = '';

    var musicModelFeatures = [
        'danceability', 'energy', 'key', 'loudness', 'mode',
        'speechiness', 'acousticness', 'instrumentalness', 'liveness',
        'valence', 'tempo', 'duration_ms', 'time_signature'
    ];

    var featureDisplayNames = {
        'danceability': '可舞性', 'energy': '能量', 'key': '调性', 'loudness': '响度',
        'mode': '调式', 'speechiness': '语言性', 'acousticness': '原声性',
        'instrumentalness': '器乐性', 'liveness': '现场感', 'valence': '情感价',
        'tempo': '节奏(BPM)', 'time_signature': '节拍', 'duration_ms': '歌曲时长'
    };

    musicModelFeatures.forEach(function(key) {
        if (data.features[key] !== undefined && featureDisplayNames[key]) {
            var value = data.features[key];
            var item = document.createElement('div');
            item.className = 'feature-item';

            var displayValue = value;
            if (typeof value === 'number') {
                if (key === 'key') {
                    var keys = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
                    displayValue = keys[Math.round(value)] || value;
                } else if (key === 'mode') {
                    displayValue = value === 1 ? '大调' : '小调';
                } else if (key === 'tempo' || key === 'time_signature') {
                    displayValue = Math.round(value);
                } else if (key === 'duration_ms') {
                    displayValue = (value / 60000).toFixed(2) + ' 分钟';
                } else if (value < 1 && value > 0) {
                    displayValue = value.toFixed(2);
                } else {
                    displayValue = value.toFixed(1);
                }
            }

            var featureDef = FEATURE_DEFINITIONS[key];
            var description = featureDef ? featureDef.description : '';

            item.innerHTML =
                '<div class="feature-name">' + featureDisplayNames[key] + '</div>' +
                '<div class="feature-value" title="' + description + '">' + displayValue + '</div>';
            featuresGrid.appendChild(item);
        }
    });

    // AI prompt data
    var promptElement = document.getElementById('aiPrompt');
    if (data.ai_prompt && typeof data.ai_prompt === 'object') {
        currentResult.ai_prompt_data = data.ai_prompt;
        try {
            promptElement.textContent = JSON.stringify(data.ai_prompt, null, 2);
        } catch (e) {
            promptElement.textContent = String(data.ai_prompt);
        }
    } else if (data.ai_prompt) {
        promptElement.textContent = String(data.ai_prompt);
    } else {
        promptElement.textContent = '{"error": "未收到特征数据"}';
    }

    var aiPlaceholder = document.getElementById('aiPromptPlaceholder');
    var aiContent = document.getElementById('aiPromptContent');
    var aiLoading = document.getElementById('aiPromptLoading');
    aiPlaceholder.classList.remove('hidden');
    aiContent.classList.add('hidden');
    aiLoading.classList.add('hidden');
    aiContent.textContent = '';
}

// ==================== 复制提示词 ====================
async function copyPrompt() {
    var promptText = document.getElementById('aiPrompt').textContent;
    var btn = document.getElementById('copyPromptBtn');
    var originalText = btn.textContent;

    if (navigator.clipboard && navigator.clipboard.writeText) {
        try {
            await navigator.clipboard.writeText(promptText);
            showToast('数据已复制到剪贴板!', 'success');
            btn.textContent = '已复制';
            setTimeout(function() { btn.textContent = originalText; }, 2000);
            return;
        } catch (error) { /* fallback */ }
    }

    try {
        var textArea = document.createElement('textarea');
        textArea.value = promptText;
        textArea.style.position = 'fixed';
        textArea.style.left = '-999999px';
        textArea.style.top = '-999999px';
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();
        var successful = document.execCommand('copy');
        document.body.removeChild(textArea);
        if (successful) {
            showToast('数据已复制到剪贴板!', 'success');
            btn.textContent = '已复制';
            setTimeout(function() { btn.textContent = originalText; }, 2000);
        } else {
            throw new Error('execCommand failed');
        }
    } catch (error) {
        var promptElement = document.getElementById('aiPrompt');
        var selection = window.getSelection();
        var range = document.createRange();
        range.selectNodeContents(promptElement);
        selection.removeAllRanges();
        selection.addRange(range);
        showToast('已选中文本, 请按 Ctrl+C 手动复制', 'error');
    }
}

// ==================== 导出 JSON ====================
function exportJson() {
    if (!currentResult) {
        showToast('没有可导出的数据', 'error');
        return;
    }
    var dataStr = JSON.stringify(currentResult, null, 2);
    var dataBlob = new Blob([dataStr], { type: 'application/json' });
    var url = URL.createObjectURL(dataBlob);
    var link = document.createElement('a');
    link.href = url;
    link.download = 'music_features_' + Date.now() + '.json';
    link.click();
    URL.revokeObjectURL(url);
    showToast('JSON 文件已导出!', 'success');
}

// ==================== 生成 AI 提示词 ====================
async function generateAiPrompt() {
    if (!currentResult || !currentResult.ai_prompt_data) {
        showToast('请先生成音乐特征', 'error');
        return;
    }

    var apiKey = document.getElementById('deepseekApiKey').value.trim();
    if (!apiKey) {
        showToast('请输入 DeepSeek API 密钥', 'error');
        document.getElementById('deepseekApiKey').focus();
        return;
    }

    var btn = document.getElementById('generateAiPromptBtn');
    var placeholder = document.getElementById('aiPromptPlaceholder');
    var content = document.getElementById('aiPromptContent');
    var loading = document.getElementById('aiPromptLoading');

    placeholder.classList.add('hidden');
    content.classList.add('hidden');
    loading.classList.remove('hidden');
    btn.disabled = true;
    btn.textContent = '生成中...';

    var statusInterval = startAiStatusCycle();

    try {
        var response = await fetch(API_BASE + '/api/generate-ai-prompt', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                api_key: apiKey,
                music_features: currentResult.ai_prompt_data
            })
        });
        var result = await response.json();

        if (result.success) {
            content.textContent = result.ai_prompt;
            loading.classList.add('hidden');
            content.classList.remove('hidden');
            showToast('AI 提示词生成成功!', 'success');
        } else {
            throw new Error(result.error || '生成失败');
        }
    } catch (error) {
        loading.classList.add('hidden');
        placeholder.classList.remove('hidden');
        showToast('生成失败: ' + error.message, 'error');
        console.error(error);
    } finally {
        clearInterval(statusInterval);
        btn.disabled = false;
        btn.textContent = '生成 AI 提示词';
    }
}

function startAiStatusCycle() {
    var statusMessages = [
        '正在分析音频特征',
        '提取情感与风格标签',
        '匹配 DeepSeek 模型参数',
        '生成最佳提示词'
    ];
    var currentIndex = 0;
    var statusTextElement = document.getElementById('aiStatusText');
    if (statusTextElement) statusTextElement.textContent = statusMessages[0];

    return setInterval(function() {
        currentIndex = (currentIndex + 1) % statusMessages.length;
        if (statusTextElement) statusTextElement.textContent = statusMessages[currentIndex];
    }, 800);
}

// ==================== Toast ====================
function showToast(message, type) {
    type = type || 'info';
    var toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = 'toast ' + type;
    setTimeout(function() { toast.classList.add('hidden'); }, 3000);
}

// ==================== 圆形进度环 ====================
function updateCircularProgress(popularity) {
    var progressBar = document.getElementById('popularityProgressBar');
    var progressText = document.getElementById('popularityScore');
    var percentage = Math.min(100, Math.max(0, popularity));
    var circumference = 2 * Math.PI * 70;
    var offset = circumference - (percentage / 100) * circumference;

    setTimeout(function() {
        progressBar.style.strokeDashoffset = offset;
        progressText.textContent = percentage.toFixed(1);
    }, 100);

    var className;
    if (percentage >= 70) { className = 'progress-high'; }
    else if (percentage >= 40) { className = 'progress-mid'; }
    else { className = 'progress-low'; }
    progressBar.className = 'progress-bar ' + className;
}

// ==================== 回退可视化 ====================
function createFallbackVisualization(features) {
    var container = document.getElementById('fallbackVisualization');

    var radarFeatures = {
        'danceability':     { name: '可舞性' },
        'energy':           { name: '能量' },
        'speechiness':      { name: '语言性' },
        'acousticness':     { name: '原声性' },
        'instrumentalness': { name: '器乐性' },
        'liveness':         { name: '现场感' },
        'valence':          { name: '情感价' }
    };

    var html = '<div class="fallback-chart-header">音乐特征可视化</div>';
    html += '<div class="fallback-bars">';

    Object.entries(radarFeatures).forEach(function(entry) {
        var key = entry[0];
        var info = entry[1];
        if (features[key] !== undefined) {
            var value = features[key];
            var percentage = Math.round(value * 100);
            var colorClass = percentage >= 70 ? 'high' : percentage >= 40 ? 'medium' : 'low';
            html +=
                '<div class="fallback-bar-item">' +
                    '<div class="fallback-bar-label">' +
                        '<span>' + info.name + '</span>' +
                        '<span>' + percentage + '%</span>' +
                    '</div>' +
                    '<div class="fallback-bar-track">' +
                        '<div class="fallback-bar-fill ' + colorClass + '" style="width:' + percentage + '%"></div>' +
                    '</div>' +
                '</div>';
        }
    });

    html += '</div>';
    container.innerHTML = html;
}

// ==================== 雷达图 (Chart.js) ====================
function createRadarChart(features) {
    if (typeof Chart === 'undefined') return;

    if (radarChart) { radarChart.destroy(); }

    var radarFeatures = {
        'danceability': '可舞性', 'energy': '能量', 'speechiness': '语言性',
        'acousticness': '原声性', 'instrumentalness': '器乐性', 'liveness': '现场感', 'valence': '情感价'
    };

    var labels = [];
    var values = [];
    Object.entries(radarFeatures).forEach(function(entry) {
        if (features[entry[0]] !== undefined) {
            labels.push(entry[1]);
            values.push((features[entry[0]] * 100).toFixed(1));
        }
    });

    var radarAccent = cssVar('--accent-green');
    var radarFg = cssVar('--text-primary');
    var radarMuted = cssVar('--text-secondary');
    var radarBg = cssVar('--bg-primary');

    var ctx = document.getElementById('featuresRadarChart').getContext('2d');
    radarChart = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: labels,
            datasets: [{
                label: '音频特征',
                data: values,
                fill: true,
                backgroundColor: colorToRgba(radarAccent, 0.15),
                borderColor: radarAccent,
                pointBackgroundColor: radarAccent,
                pointBorderColor: radarFg,
                pointHoverBackgroundColor: radarFg,
                pointHoverBorderColor: radarAccent,
                borderWidth: 2,
                pointRadius: 5,
                pointHoverRadius: 7
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: parseRgba(radarBg, 0.95),
                    titleColor: radarFg,
                    bodyColor: radarAccent,
                    borderColor: radarAccent,
                    borderWidth: 1,
                    padding: 12,
                    displayColors: false,
                    callbacks: {
                        label: function(context) { return context.label + ': ' + context.parsed.r + '%'; }
                    }
                }
            },
            scales: {
                r: {
                    beginAtZero: true,
                    max: 100, min: 0,
                    ticks: { stepSize: 20, color: radarMuted, backdropColor: 'transparent', font: { size: 11 } },
                    grid: { color: 'rgba(255, 255, 255, 0.08)' },
                    pointLabels: { color: radarMuted, font: { size: 13, weight: '600' } }
                }
            }
        }
    });
}

function colorToRgba(hex, alpha) {
    if (!hex || hex[0] !== '#') return 'rgba(30,215,96,' + alpha + ')';
    var r, g, b;
    if (hex.length === 4) {
        r = parseInt(hex[1] + hex[1], 16);
        g = parseInt(hex[2] + hex[2], 16);
        b = parseInt(hex[3] + hex[3], 16);
    } else {
        r = parseInt(hex.substr(1, 2), 16);
        g = parseInt(hex.substr(3, 2), 16);
        b = parseInt(hex.substr(5, 2), 16);
    }
    return 'rgba(' + r + ',' + g + ',' + b + ',' + alpha + ')';
}

function parseRgba(hex, alpha) {
    return colorToRgba(hex, alpha);
}

// ==================== 模式切换 ====================
function initModeTabs() {
    var musicTab = document.getElementById('tabMusicMode');
    var artistTab = document.getElementById('tabArtistMode');
    var musicPanel = document.getElementById('musicModePanel');
    var artistPanel = document.getElementById('artistModePanel');

    musicTab.addEventListener('click', function() {
        musicTab.classList.add('active');
        artistTab.classList.remove('active');
        musicPanel.classList.add('active');
        artistPanel.classList.add('hidden');
        musicPanel.classList.remove('hidden');
        artistPanel.classList.remove('active');
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });

    artistTab.addEventListener('click', function() {
        artistTab.classList.add('active');
        musicTab.classList.remove('active');
        artistPanel.classList.add('active');
        musicPanel.classList.add('hidden');
        artistPanel.classList.remove('hidden');
        musicPanel.classList.remove('active');
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
}

// ==================== 特征列表折叠 ====================
function initFeaturesToggle() {
    var toggleHeader = document.getElementById('featuresToggle');
    var contentContainer = document.getElementById('featuresGridContainer');
    var toggleText = toggleHeader.querySelector('.toggle-text');
    if (!toggleHeader || !contentContainer) return;

    var isExpanded = false;

    function togglePanel() {
        isExpanded = !isExpanded;
        if (isExpanded) {
            contentContainer.classList.remove('collapsed');
            contentContainer.classList.add('expanded');
            toggleHeader.classList.add('expanded');
            toggleHeader.setAttribute('aria-expanded', 'true');
            toggleText.textContent = '收起';
        } else {
            contentContainer.classList.remove('expanded');
            contentContainer.classList.add('collapsed');
            toggleHeader.classList.remove('expanded');
            toggleHeader.setAttribute('aria-expanded', 'false');
            toggleText.textContent = '展开';
        }
    }

    toggleHeader.addEventListener('click', togglePanel);
    toggleHeader.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            togglePanel();
        }
    });
}

// ==================== 艺术家流行度预测 ====================
async function predictArtistPopularity() {
    var releaseYear = parseInt(document.getElementById('releaseYear').value);
    var releaseMonth = parseInt(document.getElementById('releaseMonth').value);
    var artistPopularity = parseInt(document.getElementById('artistPopularity').value);
    var artistFollowers = parseInt(document.getElementById('artistFollowers').value);
    var albumTotalTracks = parseInt(document.getElementById('albumTotalTracks').value);
    var trackNumber = parseInt(document.getElementById('trackNumber').value);

    if (artistPopularity < 0 || artistPopularity > 100) {
        showToast('艺术家流行度必须在0-100之间', 'error');
        return;
    }

    try {
        showToast('正在预测...', 'info');
        var response = await fetch(API_BASE + '/api/predict/artist', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                release_year: releaseYear,
                release_month: releaseMonth,
                artist_popularity: artistPopularity,
                artist_followers: artistFollowers,
                album_total_tracks: albumTotalTracks,
                track_number: trackNumber
            })
        });
        var result = await response.json();

        if (result.success) {
            displayArtistResult(result, {
                releaseYear: releaseYear,
                releaseMonth: releaseMonth,
                artistPopularity: artistPopularity,
                artistFollowers: artistFollowers,
                albumTotalTracks: albumTotalTracks,
                trackNumber: trackNumber
            });
            showToast('预测完成!', 'success');
        } else {
            throw new Error(result.error || '预测失败');
        }
    } catch (error) {
        showToast('预测失败: ' + error.message, 'error');
        console.error(error);
    }
}

function displayArtistResult(result, inputs) {
    document.getElementById('artistEmptyState').classList.add('hidden');
    document.getElementById('artistResultContent').classList.remove('hidden');
    document.getElementById('artistPredictedPop').textContent = result.predicted_popularity.toFixed(1);

    var influence = inputs.artistPopularity >= 70 ? '高' : inputs.artistPopularity >= 40 ? '中' : '低';
    document.getElementById('artistInfluence').textContent = influence;

    var monthNames = ['1月','2月','3月','4月','5月','6月','7月','8月','9月','10月','11月','12月'];
    document.getElementById('releaseInfo').textContent = inputs.releaseYear + '年' + monthNames[inputs.releaseMonth-1];

    var featuresGrid = document.getElementById('artistFeaturesGrid');
    featuresGrid.innerHTML =
        '<div class="feature-item"><span class="feature-name">发行年份</span><span class="feature-value">' + inputs.releaseYear + '</span></div>' +
        '<div class="feature-item"><span class="feature-name">发行月份</span><span class="feature-value">' + monthNames[inputs.releaseMonth-1] + ' (' + inputs.releaseMonth + ')</span></div>' +
        '<div class="feature-item"><span class="feature-name">艺术家流行度</span><span class="feature-value">' + inputs.artistPopularity + '/100</span></div>' +
        '<div class="feature-item"><span class="feature-name">艺术家粉丝数</span><span class="feature-value">' + inputs.artistFollowers.toLocaleString() + '</span></div>' +
        '<div class="feature-item"><span class="feature-name">专辑总曲目</span><span class="feature-value">' + inputs.albumTotalTracks + '</span></div>' +
        '<div class="feature-item"><span class="feature-name">曲目编号</span><span class="feature-value">#' + inputs.trackNumber + '</span></div>';

    var insights = generateArtistInsights(result.predicted_popularity, inputs);
    document.getElementById('artistInsights').innerHTML = insights.map(function(i) { return '<div class="insight-item">' + i + '</div>'; }).join('');
}

function generateArtistInsights(predictedPop, inputs) {
    var insights = [];

    if (predictedPop >= 70) {
        insights.push('<strong>预测流行度较高</strong>：该曲目有很大潜力获得关注');
    } else if (predictedPop >= 40) {
        insights.push('<strong>预测流行度中等</strong>：属于正常表现范围');
    } else {
        insights.push('<strong>预测流行度较低</strong>：可能需要额外推广支持');
    }

    if (inputs.artistPopularity >= 70) {
        insights.push('<strong>艺术家影响力强</strong>：较高的流行度有助于新歌推广');
    } else if (inputs.artistPopularity < 30) {
        insights.push('<strong>建议提升艺术家知名度</strong>：增加社交媒体互动和演出曝光');
    }

    if (inputs.artistFollowers >= 1000000) {
        insights.push('<strong>粉丝基础雄厚</strong>：百万级粉丝将带来强大传播力');
    } else if (inputs.artistFollowers < 10000) {
        insights.push('<strong>建议扩大粉丝群</strong>：通过合作、宣传增加关注者');
    }

    var summerMonths = [6, 7, 8];
    var winterMonths = [12, 1, 2];
    if (summerMonths.includes(inputs.releaseMonth)) {
        insights.push('<strong>夏季发行</strong>：适合发布欢快、节奏感强的作品');
    } else if (winterMonths.includes(inputs.releaseMonth)) {
        insights.push('<strong>冬季发行</strong>：适合发布抒情、温暖主题的作品');
    }

    if (inputs.trackNumber <= 3) {
        insights.push('<strong>专辑前排曲目</strong>：作为开场曲更容易被听众发现');
    }
    if (inputs.albumTotalTracks > 15) {
        insights.push('<strong>大型专辑</strong>：曲目较多，建议重点推广核心单曲');
    }

    return insights;
}
