"""Create the first admin (run `alembic upgrade head` first): python seed_admin.py admin@example.com 'password'"""
import sys

from app import models  # noqa: F401
from app.database import SessionLocal
from app.models import User
from app.security import hash_password

email, password = sys.argv[1].lower(), sys.argv[2]
with SessionLocal() as db:
    db.add(User(email=email, password_hash=hash_password(password), role="admin"))
    db.commit()
print(f"admin {email} created")
