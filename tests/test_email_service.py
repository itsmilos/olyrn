
from unittest.mock import MagicMock

import pytest

from services.email_service import EmailService


@pytest.fixture
def email_service(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "test_api_key")
    monkeypatch.setenv("EMAIL_FROM", "onboarding@resend.dev")

    return EmailService()


def test_send_verification_email(email_service, monkeypatch):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"id": "test-email-id"}

    mock_post = MagicMock(return_value=mock_response)

    monkeypatch.setattr(
        "services.email_service.requests.post",
        mock_post,
    )

    result = email_service.send_verification_email(
        to_email="test@example.com",
        code="123456",
    )

    assert result == {"id": "test-email-id"}

    mock_post.assert_called_once()

    args, kwargs = mock_post.call_args

    assert args[0] == "https://api.resend.com/emails"
    assert kwargs["json"]["to"] == ["test@example.com"]
    assert kwargs["json"]["from"] == "onboarding@resend.dev"
    assert "123456" in kwargs["json"]["html"]
    assert kwargs["timeout"] == 10


def test_send_verification_email_missing_config(monkeypatch):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.delenv("EMAIL_FROM", raising=False)

    service = EmailService()

    with pytest.raises(RuntimeError, match="configuration is missing"):
        service.send_verification_email(
            to_email="test@example.com",
            code="123456",
        )


def test_send_verification_email_api_error(email_service, monkeypatch):
    mock_response = MagicMock()
    mock_response.status_code = 422
    mock_response.text = "Invalid request"

    monkeypatch.setattr(
        "services.email_service.requests.post",
        MagicMock(return_value=mock_response),
    )

    with pytest.raises(RuntimeError, match="Failed to send verification email"):
        email_service.send_verification_email(
            to_email="test@example.com",
            code="123456",
        )
