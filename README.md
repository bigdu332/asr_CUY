# ASR 语音转录工具

基于阿里 [FunASR](https://github.com/modelscope/FunASR) + [SenseVoiceSmall](https://www.modelscope.cn/models/iic/SenseVoiceSmall) 的本地语音转录工具。

## 功能

- 支持中文、英文、日语、韩语、粤语，自动识别语言
- VAD 自动分段，支持长音频（会议、播客等）
- 智能标点恢复
- 自动清理输出（无标签、格式整洁）
- Apple Silicon (MPS) / CUDA / CPU 自动选择

## 环境要求

- Python 3.10+
- 约 1GB 磁盘空间（模型文件，首次运行自动下载）
- 推荐：Apple Silicon Mac 或 NVIDIA GPU

## 快速开始

```bash
# 1. 克隆仓库
git clone https://github.com/bigdu332/asr_CUY.git
cd asr_CUY

# 2. 创建虚拟环境并安装依赖
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. 运行转录
python transcribe.py "你的音频.m4a"
```

首次运行时会自动下载三个模型（主模型 + VAD + 标点，共约 1GB），缓存到 `~/.cache/modelscope/`，后续运行直接使用缓存，无需联网。

## 支持的音频格式

mp3、wav、m4a、flac、ogg、aac 等常见格式。

## 输出

- 终端直接打印识别结果
- 自动保存到 `output/<音频名>_转录结果.txt`

## 模型说明

| 模型 | 来源 | 作用 |
|------|------|------|
| SenseVoiceSmall | 阿里达摩院 | 主 ASR 模型，多语言识别 + 情感检测 |
| fsmn-vad | 阿里达摩院 | 静音检测，长音频自动切分 |
| ct-punc | 阿里达摩院 | 标点符号恢复 |

所有模型均来自 [ModelScope](https://www.modelscope.cn/)，由 FunASR 框架自动管理。

## 已知局限

- 英文股票代码（如 BAC、FIGR）容易识别错误，需人工校对
- 连续提及多个数字时可能出现张冠李戴
- 3-4 字母短词有概率丢失
- 重复标点（如 `，，`、`。。`）偶有出现
