import httpx
import os
from sqlalchemy.orm import Session
from datetime import datetime
from app.models import Pin
from app.services.email_service import send_system_failure_email

class PinterestPublisher:
    def __init__(self):
        self.token = os.getenv("PINTEREST_TOKEN")
        self.base_url = "https://api-sandbox.pinterest.com/v5" if os.getenv("PINTEREST_ENV") == "sandbox" else "https://api.pinterest.com/v5"
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    async def get_or_create_board(self, board_name: str) -> str:
        """
        Gets a board ID by name, or creates it if it doesn't exist.
        """
        async with httpx.AsyncClient() as client:
            # First list boards
            response = await client.get(f"{self.base_url}/boards", headers=self.headers)
            if response.status_code == 200:
                boards = response.json().get('items', [])
                for b in boards:
                    if b['name'].lower() == board_name.lower():
                        return b['id']
            
            # If not found, create it
            data = {"name": board_name, "description": "Board created by automated agent"}
            create_resp = await client.post(f"{self.base_url}/boards", json=data, headers=self.headers)
            if create_resp.status_code == 201:
                return create_resp.json()['id']
            else:
                raise Exception(f"Failed to create board {board_name}: {create_resp.text}")

    async def publish_pin(self, db: Session, pin: Pin) -> bool:
        """
        Publishes an approved and scheduled pin to Pinterest.
        """
        try:
            # Default board if none is assigned
            board_name = pin.board.name if pin.board else "Discoveries"
            board_id = await self.get_or_create_board(board_name)

            data = {
                "board_id": board_id,
                "title": pin.title[:100],
                "description": pin.description[:500],
                "link": pin.url
            }
            image_url = pin.image_url
            local_path = None
            if image_url.startswith("/static/"):
                local_path = os.path.join("app", image_url.lstrip("/"))

            if local_path and os.path.exists(local_path):
                import base64
                try:
                    with open(local_path, "rb") as image_file:
                        encoded_string = base64.b64encode(image_file.read()).decode("utf-8")
                    data["media_source"] = {
                        "source_type": "image_base64",
                        "content_type": "image/jpeg",
                        "data": encoded_string
                    }
                except Exception as read_err:
                    print(f"Failed to read local image file {local_path}: {read_err}")
                    # Fallback to URL resolution
                    app_base = os.getenv("APP_BASE_URL", "http://57.129.68.183:8000")
                    image_url = f"{app_base.rstrip('/')}{image_url}"
                    data["media_source"] = {
                        "source_type": "image_url",
                        "url": image_url
                    }
            elif image_url.startswith("data:image"):
                data["media_source"] = {
                    "source_type": "image_base64",
                    "content_type": image_url.split(";")[0].split(":")[1],
                    "data": image_url.split(",")[1]
                }
            else:
                data["media_source"] = {
                    "source_type": "image_url",
                    "url": image_url
                }
                
            if pin.alt_text:
                data["alt_text"] = pin.alt_text[:500]

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/pins",
                    json=data,
                    headers=self.headers
                )

                if response.status_code == 201:
                    pin_data = response.json()
                    pin.pin_id = pin_data['id']
                    pin.status = "PUBLISHED"
                    pin.published_at = datetime.utcnow()
                    db.commit()
                    return True
                else:
                    raise Exception(f"Pinterest API returned {response.status_code}: {response.text}")

        except Exception as e:
            print(f"Publishing failed for pin {pin.id}: {str(e)}")
            pin.status = "FAILED"
            db.commit()
            send_system_failure_email("Pinterest Publisher", str(e))
            return False

    async def save_pin(self, db: Session, pin: Pin, original_pin_id: str) -> bool:
        """
        Saves (repins) an existing pin to our board.
        POST /v5/pins/{pin_id}/save
        """
        try:
            board_name = pin.board.name if pin.board else "Healthy Lifestyle"
            board_id = await self.get_or_create_board(board_name)

            data = {
                "board_id": board_id
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/pins/{original_pin_id}/save",
                    json=data,
                    headers=self.headers
                )

                if response.status_code in [200, 201]:
                    pin_data = response.json()
                    pin.pin_id = pin_data['id']
                    pin.status = "PUBLISHED"
                    pin.published_at = datetime.utcnow()
                    db.commit()
                    return True
                else:
                    raise Exception(f"Pinterest API save returned {response.status_code}: {response.text}")

        except Exception as e:
            print(f"Saving pin failed for pin {pin.id}: {str(e)}")
            pin.status = "FAILED"
            db.commit()
            send_system_failure_email("Pinterest Publisher (Save Pin)", str(e))
            return False



