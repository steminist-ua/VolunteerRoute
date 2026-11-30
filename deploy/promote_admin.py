"""Promote an existing active user using direct operator database access."""
import argparse
from app.db import DB

parser=argparse.ArgumentParser()
parser.add_argument("email")
args=parser.parse_args()
db=DB()
with db.connect() as query:
    user=query("UPDATE users SET role='admin' WHERE email=? AND status='active' RETURNING id",
               (args.email.lower().strip(),)).fetchone()
    if not user:
        raise SystemExit("Активного користувача не знайдено.")
print("Роль адміністратора встановлено.")
