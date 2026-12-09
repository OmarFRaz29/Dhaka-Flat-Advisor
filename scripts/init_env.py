"""Windows/Linux dui jaygay-i kaj kore: .env.example theke .env banay ar SECRET_KEY nijei generate kore.
Chalate: uv run python -m scripts.init_env"""
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src, dst = ROOT / ".env.example", ROOT / ".env"

if dst.exists():
    print(".env already exists, kichu change kora holo na.")
else:
    text = src.read_text(encoding="utf-8").replace("SECRET_KEY=\n", f"SECRET_KEY={secrets.token_hex(32)}\n")
    dst.write_text(text, encoding="utf-8")
    print(".env created with a new random SECRET_KEY.")
