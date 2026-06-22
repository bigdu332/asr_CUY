#!/usr/bin/env python3
"""
ASR 语音转录工具
基于 FunASR + SenseVoiceSmall，支持中/英/日/韩/粤语
首次运行自动下载模型，后续直接使用本地缓存
"""

from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess
import torch
import sys
import re
import os


def get_device():
    """自动选择最优设备"""
    if torch.backends.mps.is_available():
        return "mps"  # Apple Silicon GPU
    elif torch.cuda.is_available():
        return "cuda:0"
    return "cpu"


def clean_text(text):
    """清理标签，输出干净文本，保留分行"""
    # 移除语言、情感、音频类型标签 (如 < | zh | >, < | NEUTRAL | >)
    cleaned = re.sub(r'<\s*\|\s*[^|]+\s*\|\s*>', '', text)
    # 移除行内多余空格和制表符（但保留换行）
    cleaned = re.sub(r'[ \t]+', ' ', cleaned)
    # 在标点符号后添加换行（如果没有的话）
    cleaned = re.sub(r'([。！？；])([^\n])', r'\1\n\2', cleaned)
    # 移除多余空行（超过2个换行合并为2个）
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    # 清理每行首尾空格
    cleaned = '\n'.join(line.strip() for line in cleaned.split('\n'))
    return cleaned


def transcribe(audio_path: str):
    """
    转录音频文件，输出清理后的文本

    Args:
        audio_path: 音频文件路径
    """
    device = get_device()
    print(f"使用设备: {device}")
    print("正在加载模型（首次运行会自动下载，约 1GB，后续直接使用缓存）...")

    # 加载模型：主模型 + VAD + 标点
    # 首次运行自动从 ModelScope 下载，缓存到 ~/.cache/modelscope/
    model = AutoModel(
        model="iic/SenseVoiceSmall",
        trust_remote_code=True,
        vad_model="fsmn-vad",
        vad_kwargs={"max_single_segment_time": 30000},
        punc_model="ct-punc",
        device=device,
        disable_update=True,
    )

    print(f"开始识别: {audio_path}")
    res = model.generate(
        input=audio_path,
        cache={},
        language="auto",
        use_itn=True,
        batch_size_s=60,
        merge_vad=True,
        merge_length_s=15,
    )

    # 获取原始文本并清理
    raw_text = rich_transcription_postprocess(res[0]["text"])
    cleaned_text = clean_text(raw_text)

    # 输出到终端
    print("\n" + "=" * 50)
    print("识别结果:")
    print("=" * 50)
    print(cleaned_text)

    # 保存到文件
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(output_dir, exist_ok=True)

    audio_name = os.path.splitext(os.path.basename(audio_path))[0]
    output_path = os.path.join(output_dir, f"{audio_name}_转录结果.txt")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(cleaned_text)

    print(f"\n已保存到: {output_path}")
    return cleaned_text


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法:")
        print("  python transcribe.py <音频文件路径>")
        print("\n支持的格式: mp3, wav, m4a, flac, ogg 等常见音频格式")
        print("\n示例:")
        print('  python transcribe.py "会议录音.m4a"')
        sys.exit(1)

    audio_file = sys.argv[1]

    if not os.path.exists(audio_file):
        print(f"错误: 文件不存在 - {audio_file}")
        sys.exit(1)

    transcribe(audio_file)
