import os
import smtplib
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

load_dotenv()  # ✅ Load credentials from .env file
from background_task import background


@background(schedule=0)
def send_welcome_email_task(email, name):
    send_welcome_email(email, name)


def send_welcome_email(to_email, username):
    sender_email = os.getenv("EMAIL_HOST_USER")
    sender_password = os.getenv("EMAIL_HOST_PASSWORD")

    subject = "🎉 Welcome to Biz-Post-Wiz!"
    html = f"""
    <h2>Hi {username}, 👋</h2>
    <p>Thanks for joining <b>Biz-Post-Wiz!</b></p>
    <p>You’re now ready to create amazing AI-generated posts for your business.</p>
    <p>Let’s get started 🚀</p>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = to_email

    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, sender_password)
            print(server.sendmail(sender_email, to_email, msg.as_string()))

            # print("✅ Email sent successfully!")

    except Exception as e:
        print(f"❌ Error sending email: {e}")

# if __name__ == "__main__":

# test_email = "arvendraprajapati67@gmail.com"
# test_name = "Arvind"

# print("🚀 Testing email send...")
# send_welcome_email(test_email, test_name)
