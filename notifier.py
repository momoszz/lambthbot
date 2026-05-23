import smtplib
import os
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("lambeth_bot")

def send_notification(subject, body, screenshot_paths=None):
    """
    Sends an email notification with optional attachments.
    """
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = os.getenv("SMTP_PORT")
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    notify_email = os.getenv("NOTIFY_EMAIL")

    if not all([smtp_host, smtp_port, smtp_user, smtp_pass, notify_email]):
        logger.error("SMTP configuration is incomplete. Skipping email notification.")
        return False

    try:
        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = notify_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'plain'))

        if screenshot_paths:
            for path in screenshot_paths:
                if os.path.exists(path):
                    part = MIMEBase('application', 'octet-stream')
                    with open(path, 'rb') as file:
                        part.set_payload(file.read())
                    encoders.encode_base64(part)
                    part.add_header('Content-Disposition', f'attachment; filename={os.path.basename(path)}')
                    msg.attach(part)

        with smtplib.SMTP(smtp_host, int(smtp_port)) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)

        logger.info(f"Notification email sent: {subject}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email notification: {e}")
        return False

def format_bid_report(bids):
    """
    Formats a list of bid results into a readable string.
    bids: list of dicts {address, ref, timestamp, success, error}
    """
    report = "Lambeth Bidding Bot Report\n"
    report += "=" * 30 + "\n\n"

    for i, bid in enumerate(bids, 1):
        status = "✅ SUCCESS" if bid['success'] else "❌ FAILED"
        report += f"Property {i}:\n"
        report += f"  Status: {status}\n"
        report += f"  Address: {bid.get('address', 'N/A')}\n"
        report += f"  Reference: {bid.get('ref', 'N/A')}\n"
        report += f"  Timestamp: {bid.get('timestamp', 'N/A')}\n"
        if not bid['success']:
            report += f"  Error: {bid.get('error', 'Unknown error')}\n"
        report += "-" * 20 + "\n"

    return report
