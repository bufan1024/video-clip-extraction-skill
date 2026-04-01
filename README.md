# Video Clip Extraction Skill

从社交媒体/短视频中提取关键信息，生成精简视频剪辑。

## 功能概述

本skill采用混合方案（AI分析 + 传统视频处理工具），通过多层分析实现精准的高光时刻识别：

- **语音转录**：Whisper/faster-whisper 提供词级时间戳，实现干净剪切
- **场景检测**：ffmpeg 检测画面转换，根据视频类型调整阈值
- **内容合成**：将语音内容与场景变化结合，识别真正的关键时刻

## 核心原则

> **单一方法会遗漏关键内容。** 只有转录+场景检测+合成三者结合，才能准确识别高光时刻。

## 适用场景

| 视频类型 | 场景检测阈值 | 特点 |
|----------|--------------|------|
| TikTok/短视频 | 0.3-0.4 | 快速切换，大量转场 |
| Vlog/个人记录 | 0.5-0.6 | 较少但更有意义的转换 |
| 教学/教程 | 0.4-0.5 | 步骤转换重要 |
| 访谈/对话 | 0.4 | 说话人切换 |

## 工作流程

```
视频输入 → 分析层（并行） → 合成层 → 输出层
    │           │              │         │
    ▼           ▼              ▼         ▼
 下载/加载   Whisper转录    时间戳对齐   ffmpeg剪辑
           场景检测       与场景匹配    拼接输出
           OCR(可选)
```

### 四阶段详解

**阶段1：视频获取**
```bash
# 从URL下载
yt-dlp -f "best[height<=1080]" URL

# 获取元数据（决定处理策略）
ffprobe -v quiet -print_format json -show_format video.mp4
```

**阶段2：分析（并行执行）**
```bash
# 转录（必需）
whisper video.mp4 --model medium --output_format json

# 场景检测
ffmpeg -i video.mp4 -vf "select='gt(scene\,0.4)'" -vsync 0 keyframes/%03d.jpg
```

**阶段3：合成**
- 规则1：场景变化处有语音 = 高置信度关键时刻
- 规则2：超过10秒的语音片段含关键词 = 重要解释
- 关关键词：important, key, tip, remember, secret, step, finally, conclusion...

**阶段4：剪辑生成**
```bash
# 提取片段
ffmpeg -i video.mp4 -ss START -to END clip.mp4

# 拼接
ffmpeg -f concat -i clips.txt -c copy final.mp4
```

## 常见错误

| 错误 | 正确做法 |
|------|----------|
| 跳过转录 | Whisper揭示内容含义+词边界 |
| 统一阈值 | TikTok:0.3, Vlog:0.5, Tutorial:0.4 |
| 随意时间戳 | 使用Whisper词级时间戳实现干净剪切 |
| 仅用场景检测 | 关键时刻 = 场景变化 + 有意义的语音 |
| 使用YouTube字幕 | 无词级时间戳，精度差 |

## 禁止事项

❌ 以下行为会导致剪辑效果差：

- "只用场景检测就够了" → 遗漏语音内容
- "波形分析够了" → 波形 ≠ 词语
- "YouTube自动字幕可以" → 无词时间戳，精度低
- "手动审阅就行" → 应自动化合成
- "一个阈值通吃" → 视频类型决定阈值

## 依赖安装

```bash
# macOS
brew install ffmpeg

# 转录（推荐faster-whisper，4倍速）
pip install faster-whisper

# 下载（可选）
pip install yt-dlp

# 文字检测（可选）
pip install opencv-python
```

## 文件结构

```
easy-video-skill/
├── SKILL.md              # Skill核心文档
├── README.md             # 本说明文件
├── analyze_video.py      # 分析脚本
├── extract_clips.py      # 剪辑提取脚本
└── utils/
    ├── video_metadata.py # 视频元数据工具
    ├── timing_utils.py   # 时间戳处理工具
    └── __init__.py
```

## 快速开始

```bash
# 分析视频
python analyze_video.py video.mp4 --type tiktok --output ./output

# 创建高光剪辑
python extract_clips.py video.mp4 \
    --analysis output/video_analysis.json \
    --output highlights.mp4 \
    --duration 30
```

## 可接受的转录替代方案

除Whisper外，以下服务也可使用（**必须提供词级时间戳**）：
- AssemblyAI
- Deepgram
- Google Speech-to-Text

**不接受：** YouTube自动字幕（无词时间戳，精度差）

---

基于 [superpowers:writing-skills](https://github.com/anthropics/superpowers) TDD方法创建。