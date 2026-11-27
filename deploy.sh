#!/usr/bin/env bash
# =============================================================================
# Linux 部署辅助脚本（ECS / Alibaba Cloud Linux 3）
#
# 用法：
#   bash deploy.sh
#
# 脚本只做安装和检查，不会删除数据库、图片目录或任何已有数据。
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "============================================================"
echo "个人博客后端部署助手"
echo "项目目录：$SCRIPT_DIR"
echo "============================================================"

# 1. 检查 Python
if command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
elif command -v python >/dev/null 2>&1; then
    PYTHON=python
else
    echo "错误：未找到 Python，请先安装 Python 3.11+"
    exit 1
fi

PY_VERSION="$($PYTHON -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
echo "检测到 Python 版本：$PY_VERSION"
if ! $PYTHON -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
    echo "错误：需要 Python 3.11 或更高版本"
    exit 1
fi

# 2. 创建虚拟环境并安装依赖
if [ ! -d ".venv" ]; then
    echo "创建虚拟环境 .venv ..."
    $PYTHON -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
echo "升级 pip 并安装依赖 ..."
pip install --upgrade pip
pip install -r requirements.txt

# 3. 检查 .env
if [ ! -f ".env" ]; then
    echo
    echo "警告：未找到 .env 文件。"
    echo "已为你复制 .env.example，请编辑 .env 填写真实的 MySQL 配置后再重新运行本脚本。"
    cp .env.example .env
    exit 1
fi

# 4. 创建图片目录（不会删除已有图片）
mkdir -p uploads/covers uploads/articles
echo "图片目录已确认：$SCRIPT_DIR/uploads"

# 5. 提示数据库初始化
echo
echo "下一步："
echo "  1) 确认 MySQL 数据库已经创建（参考 scripts/create_database.sql）"
echo "  2) 执行数据库表初始化：$SCRIPT_DIR/.venv/bin/python scripts/init_db.py"
echo "  3) 可选：写入初始分类和标签：$SCRIPT_DIR/.venv/bin/python scripts/init_data.py"

# 6. 如果已配置 systemd 服务则重启
if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files | grep -q '^blog-backend.service'; then
    echo
    echo "检测到 systemd 服务 blog-backend，正在重启 ..."
    sudo systemctl restart blog-backend
    sudo systemctl status blog-backend --no-pager || true
else
    echo
    echo "未检测到 blog-backend systemd 服务。"
    echo "可参考 deploy/blog-backend.service 安装，或手动启动："
    echo "  .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1"
fi

echo
echo "部署脚本执行完成。"
