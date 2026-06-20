"""
Delete ALL pins from Pinterest account and the database.
Fetches all boards, lists all pins per board, and deletes each one.

Run: docker compose exec api python delete_all_pins.py
"""
import os
import asyncio
import httpx

from app.database import SessionLocal
from app.models import Pin

PINTEREST_TOKEN = os.getenv("PINTEREST_TOKEN")
PINTEREST_ENV = os.getenv("PINTEREST_ENV", "production")
BASE_URL = "https://api-sandbox.pinterest.com/v5" if PINTEREST_ENV == "sandbox" else "https://api.pinterest.com/v5"
HEADERS = {
    "Authorization": f"Bearer {PINTEREST_TOKEN}",
}


async def get_all_boards():
    """Fetch all boards from the account."""
    boards = []
    bookmark = None
    async with httpx.AsyncClient() as client:
        while True:
            params = {}
            if bookmark:
                params["bookmark"] = bookmark
            response = await client.get(f"{BASE_URL}/boards", headers=HEADERS, params=params)
            if response.status_code == 200:
                data = response.json()
                boards.extend(data.get("items", []))
                bookmark = data.get("bookmark")
                if not bookmark:
                    break
            else:
                print(f"  ⚠️ Error fetching boards: {response.status_code} {response.text}")
                break
    return boards


async def get_board_pins(board_id: str):
    """Fetch all pins from a specific board."""
    pins = []
    bookmark = None
    async with httpx.AsyncClient() as client:
        while True:
            params = {}
            if bookmark:
                params["bookmark"] = bookmark
            response = await client.get(
                f"{BASE_URL}/boards/{board_id}/pins",
                headers=HEADERS,
                params=params
            )
            if response.status_code == 200:
                data = response.json()
                pins.extend(data.get("items", []))
                bookmark = data.get("bookmark")
                if not bookmark:
                    break
            else:
                print(f"  ⚠️ Error fetching pins for board {board_id}: {response.status_code}")
                break
    return pins


async def delete_pin(pin_id: str):
    """Delete a single pin from Pinterest."""
    async with httpx.AsyncClient() as client:
        response = await client.delete(f"{BASE_URL}/pins/{pin_id}", headers=HEADERS)
        if response.status_code in [200, 204]:
            return True
        else:
            print(f"  ⚠️ Failed to delete pin {pin_id}: {response.status_code} {response.text}")
            return False


async def main():
    print(f"\n{'='*60}")
    print(f"DELETE ALL PINS FROM PINTEREST ACCOUNT")
    print(f"Environment: {PINTEREST_ENV}")
    print(f"API: {BASE_URL}")
    print(f"{'='*60}\n")

    # Step 1: Get all boards
    print("--- Step 1: Fetching all boards ---")
    boards = await get_all_boards()
    print(f"  Found {len(boards)} boards\n")

    # Step 2: Get all pins from each board and delete them
    total_deleted = 0
    total_failed = 0

    for board in boards:
        board_id = board["id"]
        board_name = board.get("name", "Unknown")
        print(f"--- Board: '{board_name}' (ID: {board_id}) ---")

        pins = await get_board_pins(board_id)
        print(f"  Found {len(pins)} pins")

        for pin in pins:
            pin_id = pin["id"]
            pin_title = (pin.get("title") or pin.get("description") or "Untitled")[:60]
            success = await delete_pin(pin_id)
            if success:
                total_deleted += 1
                print(f"  ✅ Deleted: {pin_id} — {pin_title}")
            else:
                total_failed += 1

    # Step 3: Clear pins from local database
    print(f"\n--- Step 3: Clearing pins from database ---")
    db = SessionLocal()
    try:
        db_count = db.query(Pin).delete()
        db.commit()
        print(f"  ✅ Deleted {db_count} pin records from DB")
    except Exception as e:
        print(f"  ⚠️ DB error: {e}")
        db.rollback()
    finally:
        db.close()

    # Summary
    print(f"\n{'='*60}")
    print(f"DONE")
    print(f"  Pinterest pins deleted: {total_deleted}")
    print(f"  Failed deletions:       {total_failed}")
    print(f"  DB records cleared:     {db_count}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    asyncio.run(main())
