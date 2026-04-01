# Video Clip Extraction Skill - OpenClaw 使用指南

本指南说明如何在 OpenClaw（或其他Claude Agent框架）中使用此skill。

## 安装Skill

### 方法1：本地Skills目录

将skill放入Claude的skills目录：

```bash
# Claude Code
mkdir -p ~/.claude/skills/video-clip-extraction
cp -r /Users/jike0/wuhaobing/my-project/easy-video-skill/* ~/.claude/skills/video-clip-extraction/

# Codex/Gemini
mkdir -p ~/.agents/skills/video-clip-extraction
cp -r /Users/jike0/wuhaobing/my-project/easy-video-skill/* ~/.agents/skills/video-clip-extraction/
```

### 方法2：项目级Skills

在项目根目录创建 `.claude/skills/`：

```bash
mkdir -p /your/project/.claude/skills/video-clip-extraction
cp -r /Users/jike0/wuhaobing/my-project/easy-video-skill/* /your/project/.claude/skills/video-clip-extraction/
```

### 方法3：配置文件引用

在项目的 `CLAUDE.md` 中添加引用：

```markdown
## Skills

本项目使用 video-clip-extraction skill 处理视频内容提取。

Skill位置: /Users/jike0/wuhaobing/my-project/easy-video-skill/SKILL.md

视频处理任务时，请先阅读此skill。
```

## 触发Skill

### 自动触发

当用户消息包含以下关键词时，agent应自动加载此skill：

- "视频剪辑"、"视频提取"
- "高光时刻"、"精彩片段"
- "关键信息"、"视频总结"
- "TikTok"、"短视频处理"
- "视频分析"、"场景检测"

### 手动调用

在对话中使用 Skill tool：

```
/skill video-clip-extraction
```

或让agent读取skill文件：

```
请阅读 /path/to/video-clip-extraction/SKILL.md 后帮我处理这个视频
```

## 使用示例

### 示例1：创建短视频高光剪辑

**用户请求：**
> "帮我从这个3分钟的TikTok视频中提取关键内容，生成一个30秒的高光剪辑"

**Agent执行流程：**

1. **加载skill** - 读取 `SKILL.md`
2. **获取元数据**
   ```bash
   ffprobe -v quiet -show_format video.mp4
   ```
3. **并行分析**
   - Whisper转录（必需）
   - 场景检测（阈值0.3-0.4，TikTok类型）
4. **合成识别高光**
   - 场景变化+语音 → 高置信度
   - 关关键词匹配 → 中置信度
5. **生成剪辑**
   ```bash
   ffmpeg -f concat -i clips.txt -c copy highlights.mp4
   ```

### 示例2：提取视频关键观点

**用户请求：**
> "这个vlog里博主表达了什么观点？把重要的部分整理出来"

**Agent执行流程：**

1. 加载skill
2. Whisper转录获取完整文本
3. 场景检测（阈值0.5-0.6）
4. 合成匹配，输出时间戳+内容摘要：
   ```
   [00:15-00:30] "最重要的观点是..." (高置信度)
   [01:20-01:45] "我的建议是..." (中置信度)
   ```

### 示例3：批量处理多个视频

**用户请求：**
> "帮我处理这10个教学视频，每个提取关键步骤"

**Agent应使用脚本：**

```bash
for video in videos/*.mp4; do
    python analyze_video.py "$video" --type tutorial --output ./analysis
done

# 合并分析结果后批量生成剪辑
python extract_clips.py batch --analysis-dir ./analysis --output-dir ./clips
```

## 与Python脚本配合

Skill提供了Python脚本用于自动化处理：

### analyze_video.py

```bash
python analyze_video.py video.mp4 \
    --type tiktok \      # 视频类型：tiktok/vlog/tutorial/interview
    --model medium \     # Whisper模型大小：tiny/base/small/medium
    --output ./output    # 输出目录
```

输出 `video_analysis.json` 包含：
- metadata: 视频信息
- transcript: 转录结果（含词级时间戳）
- scenes: 场景变化时间点
- highlights: 识别的高光时刻

### extract_clips.py

```bash
python extract_clips.py video.mp4 \
    --analysis output/video_analysis.json \
    --output highlights.mp4 \
    --duration 30 \      # 目标时长（秒）
    --precise            # 精确剪切（较慢但帧准确）
```

## Agent行为要求

当skill加载后，agent必须遵循以下行为：

### 必须做的事

✅ **必须使用转录工具**
- Whisper/faster-whisper 或提供词级时间戳的替代方案

✅ **必须根据视频类型调整阈值**
- TikTok: 0.3-0.4
- Vlog: 0.5-0.6  
- Tutorial: 0.4-0.5

✅ **必须合成分析结果**
- 场景变化+语音内容 匹配识别高光

✅ **必须使用词边界剪切**
- 从Whisper输出获取词级时间戳，避免切断词语

### 禁止做的事

❌ **禁止跳过转录**
- "只用场景检测" → 违反核心原则

❌ **禁止使用YouTube字幕**
- 无词时间戳，精度不够

❌ **禁止统一阈值**
- 不同视频类型需要不同阈值

❌ **禁止随意时间戳剪切**
- 必须使用转录提供的词边界

## 常见问题

### Q: 没有安装Whisper怎么办？

**A:** 安装faster-whisper（推荐，4倍速）：
```bash
pip install faster-whisper
```

或使用提供词级时间戳的替代服务（AssemblyAI、Deepgram）。

### Q: 视频太长怎么处理？

**A:** 根据时长选择策略：
- <1分钟: 全量分析
- 1-5分钟: 场景+语音采样
- 5-10分钟: 分块处理
- >10分钟: 仅处理指定时间范围

### Q: 用户想用YouTube字幕怎么办？

**A:** 解释并拒绝：
> "YouTube自动字幕不提供词级时间戳，会导致剪辑切断词语。请使用Whisper或支持词时间戳的服务。"

### Q: 用户说"太麻烦，随便剪一下就行"怎么办？

**A:** 提供快速选项但保持核心流程：
- 使用更小的Whisper模型（tiny/base）
- 使用keyframe剪切（`-ss` before `-i`）
- 但**仍需转录**，不能完全跳过

## Skill文件说明

| 文件 | 作用 | 必读程度 |
|------|------|----------|
| `SKILL.md` | 核心文档，定义workflow和规则 | **必须阅读** |
| `README.md` | 功能介绍和概览 | 建议阅读 |
| `analyze_video.py` | 分析脚本实现 | 使用时参考 |
| `extract_clips.py` | 剪辑脚本实现 | 使用时参考 |
| `utils/*.py` | 工具函数 | 需要时查阅 |

## 调试技巧

如果agent行为不符合skill要求：

1. **检查skill是否加载**
   - 确认agent读取了 `SKILL.md`
   - 查看agent是否引用了skill中的具体规则

2. **检查Red Flags是否生效**
   - agent应拒绝跳过转录
   - agent应拒绝使用YouTube字幕

3. **检查阈值是否正确**
   - TikTok视频应使用0.3-0.4
   - Vlog视频应使用0.5-0.6

---

**创建日期:** 2026-03-31  
**基于:** superpowers:writing-skills TDD方法