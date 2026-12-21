from unittest.mock import MagicMock, patch
import pytest
from datetime import datetime, timedelta, timezone
from services.verification_service import VerificationService


@pytest.fixture
def verification_service():
    mock_db = MagicMock()
    service = VerificationService(mock_db)

    return service, mock_db


def test_generate_code(verification_service):
    service, mock_db = verification_service

    code = service.generate_code()

    assert len(code) == 6
    assert code.isdigit()


@patch("services.verification_service.hash_password")
def test_hash_code(mock_hash_password, verification_service):
    service, mock_db = verification_service

    mock_hash_password.return_value = "hashed_code"

    result = service.hash_code("123456")

    assert result == "hashed_code"
    mock_hash_password.assert_called_once_with("123456")


@patch("services.verification_service.verify_password")
def test_verify_code(mock_verify_password, verification_service):
    service, mock_db = verification_service

    mock_verify_password.return_value = True

    result = service.verify_code("123456", "hashed_code")

    assert result is True
    mock_verify_password.assert_called_once_with(
        "123456",
        "hashed_code",
    )


@patch("services.verification_service.hash_password")
@patch("services.verification_service.secrets.randbelow")
def test_create_code(mock_randbelow, mock_hash_password, verification_service):
    service, mock_db = verification_service

    mock_randbelow.return_value = 123456
    mock_hash_password.return_value = "hashed_code"

    result = service.create_code(
        user_id="user-123",
        purpose="registration",
    )

    assert result == "123456"

    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once()

    created_code = mock_db.add.call_args[0][0]

    assert created_code.user_id == "user-123"
    assert created_code.hashed_code == "hashed_code"
    assert created_code.purpose == "registration"
    assert created_code.failed_attempts == 0


@patch("services.verification_service.verify_password")
def test_validate_code_success(mock_verify, verification_service):
    service, mock_db = verification_service

    mock_code = MagicMock()
    mock_code.expires_at = service_time = __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc
    ) + __import__("datetime").timedelta(minutes=5)
    mock_code.failed_attempts = 0
    mock_code.hashed_code = "hashed_code"

    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_code
    mock_verify.return_value = True

    result = service.validate_code("user-123", "registration", "123456")

    assert result == "valid"
    mock_db.delete.assert_called_once_with(mock_code)
    mock_db.commit.assert_called_once()


@patch("services.verification_service.verify_password")
def test_validate_code_invalid(mock_verify, verification_service):
    service, mock_db = verification_service

    mock_code = MagicMock()
    from datetime import datetime, timedelta, timezone
    mock_code.expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)
    mock_code.failed_attempts = 0
    mock_code.hashed_code = "hashed_code"

    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_code
    mock_verify.return_value = False

    result = service.validate_code("user-123", "registration", "000000")

    assert result == "invalid_code"
    assert mock_code.failed_attempts == 1
    mock_db.commit.assert_called_once()
    mock_db.delete.assert_not_called()


def test_validate_code_not_found(verification_service):
    service, mock_db = verification_service

    mock_db.execute.return_value.scalar_one_or_none.return_value = None

    result = service.validate_code("user-123", "registration", "123456")

    assert result == "invalid_code"
    mock_db.commit.assert_not_called()
    mock_db.delete.assert_not_called()


def test_validate_code_expired(verification_service):
    service, mock_db = verification_service

    from datetime import datetime, timedelta, timezone

    mock_code = MagicMock()
    mock_code.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)

    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_code

    result = service.validate_code("user-123", "registration", "123456")

    assert result == "expired_code"
    mock_db.delete.assert_called_once_with(mock_code)
    mock_db.commit.assert_called_once()


def test_validate_code_too_many_attempts(verification_service):
    service, mock_db = verification_service

    mock_code = MagicMock()
    mock_code.expires_at = __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc
    ) + __import__("datetime").timedelta(minutes=5)
    mock_code.failed_attempts = 5

    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_code

    result = service.validate_code("user-123", "registration", "123456")

    assert result == "too_many_attempts"
    mock_db.delete.assert_called_once_with(mock_code)
    mock_db.commit.assert_called_once()


def test_can_resend_code_after_cooldown(verification_service):
    service, mock_db = verification_service

    mock_code = MagicMock()
    mock_code.created_at = datetime.now(timezone.utc) - timedelta(seconds=61)

    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_code

    result = service.can_resend_code(
        user_id="user-123",
        purpose="registration",
    )

    assert result is True


def test_cannot_resend_code_before_cooldown(verification_service):
    service, mock_db = verification_service

    mock_code = MagicMock()
    mock_code.created_at = datetime.now(timezone.utc) - timedelta(seconds=30)

    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_code

    result = service.can_resend_code(
        user_id="user-123",
        purpose="registration",
    )

    assert result is False