import os
import smtplib
from app.database import SessionLocal
from app.models import Pin
from app.services.email_service import send_pin_approval_email

# Force the SMTP host to localhost
os.environ["SMTP_HOST"] = "127.0.0.1"
os.environ["SMTP_PORT"] = "2525"

def run_test():
    db = SessionLocal()
    pins = db.query(Pin).all()
    
    if pins:
        print(f"Sending approval email with {len(pins)} pins...")
        try:
            # We will grab the last 3 pins because they contain the newly generated Nano Banana images
            send_pin_approval_email(pins[-3:])
            print("Email test completed.")
        except Exception as e:
            print(f"Failed to send: {e}")
    else:
        print("No pins found in the database to send.")

if __name__ == "__main__":
    run_test()
