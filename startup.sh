#!/bin/bash

echo "🚀 Запуск Money Movement Graph API..."
echo "========================================"

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не найден. Установите Python3."
    exit 1
fi

# Переход в директорию backend
cd backend

# Создание виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создаем виртуальное окружение..."
    python3 -m venv venv
fi

# Активация окружения
source venv/bin/activate

# Установка зависимостей
echo "📦 Устанавливаем зависимости..."
pip install --upgrade pip
pip install fastapi uvicorn pydantic networkx numpy pandas

# Запуск сервера
echo ""
echo "========================================"
echo "🌐 Запускаем сервер на http://localhost:8000"
echo "📚 Документация API: http://localhost:8000/docs"
echo "💻 Веб-интерфейс: откройте ../frontend/index.html в браузере"
echo "🔄 Для остановки нажмите Ctrl+C"
echo "========================================"
echo ""

python3 app.py