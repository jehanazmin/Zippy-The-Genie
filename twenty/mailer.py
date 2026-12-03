import smtplib
import ssl
from email.message import EmailMessage

from twenty.settings import flag, optional

PROVIDERS = {
    "gmail.com": ("smtp.gmail.com", 587),
    "googlemail.com": ("smtp.gmail.com", 587),
    "outlook.com": ("smtp-mail.outlook.com", 587),
    "hotmail.com": ("smtp-mail.outlook.com", 587),
    "live.com": ("smtp-mail.outlook.com", 587),
    "msn.com": ("smtp-mail.outlook.com", 587),
    "yahoo.com": ("smtp.mail.yahoo.com", 587),
    "ymail.com": ("smtp.mail.yahoo.com", 587),
    "icloud.com": ("smtp.mail.me.com", 587),
    "me.com": ("smtp.mail.me.com", 587),
}

class MailProblem(RuntimeError):
    pass

def guess_server(address: str):
    domain = address.rsplit("@", 1)[-1].strip().lower()
    return PROVIDERS.get(domain)

def current():
    return {"host": optional("SMTP_HOST"), "port": int(optional("SMTP_PORT", "587")),
            "user": optional("SMTP_USER"), "password": optional("SMTP_PASSWORD"),
            "starttls": flag("SMTP_STARTTLS", True),
            "sender": optional("MAIL_FROM") or optional("MAIL_ADDRESS") or optional("SMTP_USER")}

def send(to: str, subject: str, body: str, server: dict | None = None):
    server = server or current()
    if not server.get("host"):
        raise MailProblem("Email is not set up.")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = server.get("sender") or server.get("user") or "no-reply@localhost"
    message["To"] = to
    message.set_content(body)
    port = int(server.get("port") or 587)
    try:
        if port == 465:
            smtp = smtplib.SMTP_SSL(server["host"], port, timeout=20, context=ssl.create_default_context())
        else:
            smtp = smtplib.SMTP(server["host"], port, timeout=20)
        with smtp:
            if port != 465 and server.get("starttls", True):
                smtp.starttls(context=ssl.create_default_context())
            if server.get("user"):
                smtp.login(server["user"], server.get("password") or "")
            smtp.send_message(message)
    except smtplib.SMTPAuthenticationError:
        raise MailProblem("The mail server rejected the email address or app password.") from None
    except (smtplib.SMTPException, OSError) as error:
        raise MailProblem(f"Could not send the email ({type(error).__name__}). Check the server and port.") from None

def send_reset_email(to: str, username: str, link: str):
    send(to, "Reset your Twenty Questions password",
         f"Hi {username},\n\n"
         "Someone asked to reset the password for your Twenty Questions account.\n"
         f"Open this link within 30 minutes to choose a new one:\n\n{link}\n\n"
         "If this was not you, you can ignore this email. Your password stays the same.\n")

def send_test_email(server: dict):
    send(server["user"], "Twenty Questions test email",
         "This is a test from Twenty Questions. Email works, so Forgot password can send reset links.\n", server)
