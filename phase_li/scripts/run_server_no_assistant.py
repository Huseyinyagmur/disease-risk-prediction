"""Phase LI — E4: gerçek sunucuyu, asistan Ollama'ya ulaşamaz durumdayken başlatır (Ollama servisi durdurulmaz).
Yalnız bellekteki adres değişir: dinlenmeyen bir yerel port. Dosya değişmez.
Kullanım: app/backend/.venv/Scripts/python.exe -B phase_li/scripts/run_server_no_assistant.py"""
import socket
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'app/backend'))
import uvicorn  # noqa: E402
from healthrisk_api import main  # noqa: E402

s = socket.socket()
s.bind(('127.0.0.1', 0))
port = s.getsockname()[1]
s.close()
main.get_assistant().ollama.url = f'http://127.0.0.1:{port}'
main.get_service()
uvicorn.run(main.app, host='127.0.0.1', port=8000, log_level='info', access_log=False)
