import smtplib
from email.message import EmailMessage
from shared.config import setting

def send_reset_email(recipient,username,token):
    mode=setting('MAIL_MODE','mailpit').lower()
    if mode=='off': return False
    host=setting('MAILPIT_HOST','127.0.0.1'); port=int(setting('MAILPIT_PORT','1025'))
    url=setting('SITE_URL','http://localhost:3100')+'/reset#token='+token
    message=EmailMessage();message['Subject']='AI Arcade password reset';message['From']='no-reply@ai-arcade.local';message['To']=recipient
    message.set_content(f"Hello {username},\n\nUse this one-time link within 30 minutes:\n{url}\n\nIf you did not request this, ignore this email.")
    try:
        with smtplib.SMTP(host,port,timeout=5) as smtp: smtp.send_message(message)
        return True
    except Exception:
        # Do not print reset tokens or links into application logs.
        return False
