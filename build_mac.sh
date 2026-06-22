#!/bin/bash
# ============================================================
#  macOS 打包脚本 —— 生成 ASR语音转录.app + DMG 安装包
#  用法: bash build_mac.sh
# ============================================================
set -e

APP_NAME="ASR语音转录"
DIST_DIR="dist"
DMG_NAME="${APP_NAME}.dmg"

echo "====================================================="
echo "  ASR 语音转录工具 · macOS 打包"
echo "====================================================="

# ── 1. 检查 Python 环境 ──────────────────────────────────
echo ""
echo "[1/5] 检查依赖环境..."
python3 --version || { echo "❌ 未找到 python3，请先安装 Python 3.10+"; exit 1; }

# ── 2. 安装依赖 ──────────────────────────────────────────
echo ""
echo "[2/5] 安装/更新依赖..."
pip3 install -r requirements.txt pyinstaller --quiet

# ── 3. 清理旧产物 ────────────────────────────────────────
echo ""
echo "[3/5] 清理旧构建..."
rm -rf build dist __pycache__

# ── 4. PyInstaller 打包 ──────────────────────────────────
echo ""
echo "[4/5] 开始打包（首次可能需要几分钟）..."
pyinstaller app.spec --noconfirm --clean

# ── 5. 创建 DMG ──────────────────────────────────────────
echo ""
echo "[5/5] 创建 DMG 安装包..."

if command -v create-dmg &>/dev/null; then
    # 使用 create-dmg（brew install create-dmg）生成精美 DMG
    create-dmg \
        --volname "${APP_NAME}" \
        --window-pos 200 120 \
        --window-size 600 400 \
        --icon-size 100 \
        --icon "${APP_NAME}.app" 175 190 \
        --hide-extension "${APP_NAME}.app" \
        --app-drop-link 425 190 \
        "${DIST_DIR}/${DMG_NAME}" \
        "${DIST_DIR}/${APP_NAME}.app"
else
    # 降级方案：用系统 hdiutil 创建简单 DMG
    echo "  (提示: 安装 create-dmg 可生成更精美的 DMG: brew install create-dmg)"
    hdiutil create \
        -volname "${APP_NAME}" \
        -srcfolder "${DIST_DIR}/${APP_NAME}.app" \
        -ov -format UDZO \
        "${DIST_DIR}/${DMG_NAME}"
fi

echo ""
echo "====================================================="
echo "✅ 打包完成！"
echo "   .app  →  ${DIST_DIR}/${APP_NAME}.app"
echo "   .dmg  →  ${DIST_DIR}/${DMG_NAME}"
echo "====================================================="
