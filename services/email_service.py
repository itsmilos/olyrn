import os
import requests
from dotenv import load_dotenv

load_dotenv()

class EmailService:
    def __init__(self):
        self.api_key = os.getenv("RESEND_API_KEY")
        self.from_email = os.getenv("EMAIL_FROM")
        self.api_url = "https://api.resend.com/emails"

    def send_verification_email(self, to_email: str, code: str):
        if not self.api_key or not self.from_email:
            raise RuntimeError("Resend email configuration is missing")

        payload = {
            "from": self.from_email,
            "to": [to_email],
            "subject": "Verify your OLYRN account",
            "html": f"""
                <div style="font-family: Arial, sans-serif; max-width: 480px; margin: auto;">
                    <h2>Welcome to OLYRN!</h2>
                    <p>Use the following code to verify your email address:</p>
                    <h1 style="letter-spacing: 8px;">{code}</h1>
                    <p>This code expires in 5 minutes.</p>
                    <p>If you did not create an account, you can ignore this email.</p>
                </div>
            """,
        }

        response = requests.post(
            self.api_url,
            json=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=10,
        )

        if response.status_code not in (200, 201):
            raise RuntimeError(
                f"Failed to send verification email: {response.text}"
            )

        return response.json()
