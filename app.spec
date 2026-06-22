# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec 文件
macOS / Windows 通用（PyInstaller 会根据平台自动处理）

打包命令：
  pyinstaller app.spec
"""

import sys

# ── 基础配置 ──────────────────────────────────────────────────────────────
app_name = "ASR语音转录"

# FunASR 需要带入的隐式导入（模型加载时动态 import）
hidden_imports = [
    # funasr 核心
    "funasr",
    "funasr.auto.auto_model",
    "funasr.utils.postprocess_utils",
    "funasr.models.sense_voice.model",
    "funasr.models.fsmn_vad.model",
    "funasr.models.ct_transformer.model",
    # modelscope
    "modelscope",
    "modelscope.hub.snapshot_download",
    # torch
    "torch",
    "torchaudio",
    "torchaudio.backend.soundfile_backend",
    "torchaudio.backend.sox_io_backend",
    # 其他常用
    "soundfile",
    "librosa",
    "numpy",
    "scipy",
    "packaging",
    "huggingface_hub",
    "filelock",
    "requests",
    "certifi",
    "charset_normalizer",
    "urllib3",
    "idna",
    "yaml",
    "omegaconf",
    "hydra",
    "einops",
    "transformers",
    "safetensors",
    "tiktoken",
]

# 需要整体复制的数据包（funasr/modelscope 含大量非 .py 资源）
datas = []

# ── Analysis ──────────────────────────────────────────────────────────────
a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 排除不需要的大包，减少体积
        "matplotlib",
        "PIL",
        "IPython",
        "notebook",
        "jupyter",
        "sphinx",
        "pytest",
        "setuptools",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

# ── 根据平台生成不同产物 ────────────────────────────────────────────────
if sys.platform == "darwin":
    # macOS → .app bundle
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=app_name,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,          # 无终端窗口
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,       # 保持原生架构（Apple Silicon / Intel）
        codesign_identity=None,
        entitlements_file=None,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name=app_name,
    )
    app = BUNDLE(
        coll,
        name=f"{app_name}.app",
        icon=None,              # 如有图标可换成 "icon.icns"
        bundle_identifier="com.asr.sensevoice",
        version="1.0.0",
        info_plist={
            "NSHighResolutionCapable": True,
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleDisplayName": app_name,
            "NSHumanReadableCopyright": "ASR Tool",
        },
    )

else:
    # Windows → 单目录 .exe（推荐，比单文件启动快）
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=app_name,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,          # 无黑色命令行窗口
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=None,              # 如有图标可换成 "icon.ico"
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name=app_name,
    )
