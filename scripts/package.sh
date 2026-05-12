#!/bin/sh
# Создать архив для распространения (tar.gz)
# Использование: ./scripts/package.sh

set -e
cd "$(dirname "$0")/.."

NAME="mlops-platform"
VERSION=$(date +%Y%m%d)
ARCHIVE="${NAME}-${VERSION}.tar.gz"

echo "Создание архива $ARCHIVE..."
tar --exclude='.git' --exclude='node_modules' --exclude='__pycache__' \
    --exclude='*.pyc' --exclude='.env' --exclude='venv' \
    --exclude='test.db' --exclude='.cursor' \
    -czvf "$ARCHIVE" .

echo ""
echo "Готово: $ARCHIVE"
echo "Передача пользователю: скопируйте файл, пользователь распаковывает и запускает ./start.sh (или start.bat на Windows)"
