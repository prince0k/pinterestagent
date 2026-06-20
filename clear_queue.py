from app.database import SessionLocal
from app.models import Pin, Opportunity

db = SessionLocal()
db.query(Pin).delete()
db.query(Opportunity).delete()
db.commit()
print("✅ All pins and opportunities successfully cleared from the queue!")
