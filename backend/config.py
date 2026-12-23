import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

OPECODE_BASE_URL = os.getenv("OPECODE_BASE_URL", "http://localhost:54321")
OPECODE_USERNAME = os.getenv("OPENCODE_SERVER_USERNAME", "")
OPECODE_PASSWORD = os.getenv("OPENCODE_SERVER_PASSWORD", "")
# 形如 provider/model，例如 deepseek/deepseek-flash
OPECODE_MODEL = os.getenv("OPENCODE_MODEL", "deepseek/deepseek-flash")
DB_PATH = BASE_DIR / "data.db"
