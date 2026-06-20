import os
import smtplib
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from typing import List
from app.models import Opportunity, Pin

def send_email(subject: str, html_content: str, to_email: str = None, attachments: list = None):
    smtp_host = os.getenv("SMTP_HOST", "localhost")
    smtp_port = int(os.getenv("SMTP_PORT", 25))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    from_email = os.getenv("EMAIL_FROM", "hello@stewartlucas.com")
    
    if not to_email:
        to_email = os.getenv("ADMIN_EMAIL")
        
    if attachments:
        msg = MIMEMultipart("related")
        msg["Subject"] = subject
        msg["From"] = from_email
        msg["To"] = to_email
        
        msg_alternative = MIMEMultipart("alternative")
        msg.attach(msg_alternative)
        msg_alternative.attach(MIMEText(html_content, "html"))
        
        for att in attachments:
            msg.attach(att)
    else:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = from_email
        msg["To"] = to_email
        msg.attach(MIMEText(html_content, "html"))
    
    try:
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            if smtp_user and smtp_password:
                server.login(smtp_user, smtp_password)
            server.sendmail(from_email, to_email, msg.as_string())
        print(f"Email sent successfully to {to_email}")
        return True
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False

def send_opportunity_approval_email(opportunities: List[Opportunity]):
    """
    Email 1: Pinterest Opportunities Ready For Review
    """
    if not opportunities:
        return
        
    base_url = os.getenv("APP_BASE_URL", "http://57.129.68.183:8000")
    html = "<h2>Pinterest Opportunities Ready For Review</h2><ul>"
    for opp in opportunities:
        img_tag = f'<br><img src="{opp.source_pin_image}" width="150" style="margin-top: 10px; border-radius: 8px;"><br>' if opp.source_pin_image else ''
        source_link = f'<strong>Source Pin:</strong> <a href="{opp.source_pin_url}" target="_blank">View on Pinterest</a><br>' if opp.source_pin_url else ''
        
        html += f"""
        <li style="margin-bottom: 20px; border-bottom: 1px solid #eee; padding-bottom: 15px;">
            {img_tag}
            <strong>Topic:</strong> {opp.topic}<br>
            <strong>Score:</strong> {opp.final_score}<br>
            {source_link}
            <strong>URL:</strong> {opp.source_pin_url or (opp.page.url if opp.page else 'N/A')}<br>
            <a href="{base_url}/api/opportunities/{opp.id}/approve">Approve</a> | 
            <a href="{base_url}/api/opportunities/{opp.id}/reject">Reject</a>
        </li>
        """
    html += "</ul>"
    
    send_email("Pinterest Opportunities Ready For Review", html)

def send_pin_approval_email(pins: List[Pin]):
    """
    Email 2: Pinterest Pins Ready For Approval
    """
    if not pins:
        return
        
    base_url = os.getenv("APP_BASE_URL", "http://57.129.68.183:8000")
    html = "<h2>Pinterest Pins Ready For Approval</h2>"
    attachments = []
    
    for pin in pins:
        img_src = pin.image_url
        if img_src and img_src.startswith("data:image"):
            try:
                b64_data = img_src.split(",")[1]
                image_data = base64.b64decode(b64_data)
                img = MIMEImage(image_data)
                img.add_header('Content-ID', f'<pin_image_{pin.id}>')
                img.add_header('Content-Disposition', 'inline', filename=f'pin_{pin.id}.jpg')
                attachments.append(img)
                img_src = f"cid:pin_image_{pin.id}"
            except Exception as e:
                print(f"Failed to attach image for pin {pin.id}: {e}")
                
        html += f"""
        <div style="border: 1px solid #ccc; padding: 10px; margin-bottom: 20px;">
            <img src="{img_src}" width="200" alt="{pin.alt_text}"><br>
            <strong>Title:</strong> {pin.title}<br>
            <strong>Description:</strong> {pin.description}<br>
            <strong>Target URL:</strong> {pin.url}<br>
            <a href="{base_url}/api/pins/{pin.id}/approve">Approve & Schedule</a> | 
            <a href="{base_url}/api/pins/{pin.id}/reject">Reject</a>
        </div>
        """
        
    send_email("Pinterest Pins Ready For Approval", html, attachments=attachments)

def send_system_failure_email(module_name: str, error_message: str):
    """
    Sends an alert to the admin if a critical background task fails.
    """
    html = f"""
    <h2>⚠️ System Failure Alert</h2>
    <p>The Pinterest Growth Automation Platform encountered an error in the <strong>{module_name}</strong>.</p>
    <div style="background-color: #fee2e2; border: 1px solid #ef4444; padding: 15px; border-radius: 5px;">
        <p style="color: #991b1b; font-family: monospace;">{error_message}</p>
    </div>
    <p>Please check the server logs for more details.</p>
    """
    send_email(f"System Alert: Failure in {module_name}", html)
