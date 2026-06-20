import base64
from app.database import SessionLocal
from app.models import Pin

db = SessionLocal()
pins = db.query(Pin).all()

for p in pins:
    print(f"Title: {p.title}")
    print(f"Description: {p.description}")
    print(f"URL: {p.url}")
    
    if p.image_url and p.image_url.startswith("data:image"):
        b64_data = p.image_url.split(",")[1]
        with open(f"/app/pin_{p.id}.jpg", "wb") as f:
            f.write(base64.b64decode(b64_data))
        print(f"Saved image to pin_{p.id}.jpg")
    print("---")
