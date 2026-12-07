import os
import sys

# Ensure backend package is importable when Vercel runs api/index.py
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.core.database import Base, SessionLocal, engine
from app.main import app
from app.utils.seed import seed_database

# Ensure tables & demo seed are initialized on serverless cold start
Base.metadata.create_all(bind=engine)
_db = SessionLocal()
try:
    seed_database(_db)
finally:
    _db.close()
