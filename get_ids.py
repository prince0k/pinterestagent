from app.database import SessionLocal
from app.models import Pin

db = SessionLocal()
pins = db.query(Pin).all()
for p in pins:
    print(f"http://57.129.68.183:8000/api/pins/{p.id}/approve")
