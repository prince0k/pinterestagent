"""
Delete all curated pins from Pinterest API and the database.
Run inside the Docker container:
  docker compose exec api python delete_curated_pins.py
"""
import os
import asyncio
import httpx

# Don't load .env — docker-compose provides the correct DATABASE_URL
from app.database import SessionLocal
from app.models import Pin

PINTEREST_TOKEN = os.getenv("PINTEREST_TOKEN")
PINTEREST_ENV = os.getenv("PINTEREST_ENV", "production")
BASE_URL = "https://api-sandbox.pinterest.com/v5" if PINTEREST_ENV == "sandbox" else "https://api.pinterest.com/v5"
HEADERS = {
    "Authorization": f"Bearer {PINTEREST_TOKEN}",
}


async def delete_pin_from_pinterest(pin_id: str) -> bool:
    """Delete a pin from Pinterest using DELETE /v5/pins/{pin_id}"""
    async with httpx.AsyncClient() as client:
        response = await client.delete(
            f"{BASE_URL}/pins/{pin_id}",
            headers=HEADERS
        )
        if response.status_code in [200, 204]:
            print(f"  ✅ Deleted from Pinterest: {pin_id}")
            return True
        else:
            print(f"  ⚠️ Pinterest API returned {response.status_code} for {pin_id}: {response.text}")
            return False


async def main():
    db = SessionLocal()
    try:
        all_pins = db.query(Pin).all()
        print(f"\n{'='*60}")
        print(f"Found {len(all_pins)} pins in the database")
        print(f"{'='*60}\n")

        if not all_pins:
            print("No pins to delete.")
            return

        # Step 1: Delete from Pinterest API
        print("--- Step 1: Deleting pins from Pinterest API ---")
        for pin in all_pins:
            if pin.pin_id:
                await delete_pin_from_pinterest(pin.pin_id)
            else:
                print(f"  ⏭️ Pin DB#{pin.id} has no Pinterest pin_id, skipping API delete")

        # Step 2: Delete from database
        print("\n--- Step 2: Deleting pins from database ---")
        count = db.query(Pin).delete()
        db.commit()
        print(f"  ✅ Deleted {count} pin records from the database")

        # Verify
        remaining = db.query(Pin).count()
        print(f"\n--- Verification ---")
        print(f"Remaining pins in DB: {remaining}")
        print(f"{'='*60}")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
