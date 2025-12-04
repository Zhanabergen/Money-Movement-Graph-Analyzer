# hakaton.py - точка входа для запуска
import uvicorn
from app import app

if __name__ == "__main__":
    print("🚀 Запуск Money Movement Graph API...")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=True
    )