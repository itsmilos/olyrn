
from unittest.mock import MagicMock, patch

import pytest

from services.user_service import UserService


@pytest.fixture
def user_service():
    mock_db = MagicMock()
    mock_db.execute.return_value.scalar_one_or_none.return_value = None

    service = UserService(mock_db)

    return service, mock_db


def test_get_user_by_email(user_service):
    service, mock_db = user_service

    mock_user = MagicMock()
    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_user

    result = service.get_user_by_email("test@test.com")

    assert result == mock_user
    mock_db.execute.assert_called_once()


def test_get_user_by_email_not_found(user_service):
    service, mock_db = user_service

    mock_db.execute.return_value.scalar_one_or_none.return_value = None

    result = service.get_user_by_email("unknown@test.com")

    assert result is None


def test_get_user_by_username(user_service):
    service, mock_db = user_service

    mock_user = MagicMock()
    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_user

    result = service.get_user_by_username("testuser")

    assert result == mock_user
    mock_db.execute.assert_called_once()


def test_get_user_by_username_not_found(user_service):
    service, mock_db = user_service

    mock_db.execute.return_value.scalar_one_or_none.return_value = None

    result = service.get_user_by_username("unknown")

    assert result is None


@patch("services.user_service.hash_password")
def test_create_user(mock_hash_password, user_service):
    service, mock_db = user_service

    mock_hash_password.return_value = "hashed_password"

    result = service.create_user(
        username="testuser",
        email="test@test.com",
        password="password123",
    )

    assert result.username == "testuser"
    assert result.email == "test@test.com"
    assert result.hashed_password == "hashed_password"
    assert result.is_verified is False

    mock_hash_password.assert_called_once_with("password123")
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once_with(result)


def test_create_user_existing_email(user_service):
    service, mock_db = user_service

    existing_user = MagicMock()
    service.get_user_by_email = MagicMock(return_value=existing_user)

    result = service.create_user(
        username="newuser",
        email="existing@test.com",
        password="password123",
    )

    assert result == {
        "error": "User with this email already exists!"
    }

    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()


def test_create_user_existing_username(user_service):
    service, mock_db = user_service

    service.get_user_by_email = MagicMock(return_value=None)
    service.get_user_by_username = MagicMock(return_value=MagicMock())

    result = service.create_user(
        username="existinguser",
        email="new@test.com",
        password="password123",
    )

    assert result == {
        "error": "User with this username already exists!"
    }

    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()


def test_create_user_commit_failure(user_service):
    service, mock_db = user_service

    mock_db.commit.side_effect = Exception("Database error")

    with pytest.raises(Exception, match="Database error"):
        service.create_user(
            username="testuser",
            email="test@test.com",
            password="password123",
        )

    mock_db.rollback.assert_called_once()


@patch("services.user_service.verify_password")
def test_authenticate_user_success(mock_verify, user_service):
    service, mock_db = user_service

    mock_user = MagicMock()
    mock_user.hashed_password = "hashed_password"

    service.get_user_by_email = MagicMock(return_value=mock_user)
    mock_verify.return_value = True

    result = service.authenticate_user("test@test.com", "password123")

    assert result == mock_user
    mock_verify.assert_called_once_with("password123", "hashed_password")


@patch("services.user_service.verify_password")
def test_authenticate_user_wrong_password(mock_verify, user_service):
    service, mock_db = user_service

    mock_user = MagicMock()
    mock_user.hashed_password = "hashed_password"

    service.get_user_by_email = MagicMock(return_value=mock_user)
    mock_verify.return_value = False

    result = service.authenticate_user("test@test.com", "wrongpassword")

    assert result is None


def test_authenticate_user_nonexistent_user(user_service):
    service, mock_db = user_service

    service.get_user_by_email = MagicMock(return_value=None)

    result = service.authenticate_user("unknown@test.com", "password123")

    assert result is None

def test_verify_user_email(user_service):
    service, mock_db = user_service

    mock_user = MagicMock()
    mock_user.is_verified = False

    result = service.verify_user_email(mock_user)

    assert result == mock_user
    assert mock_user.is_verified is True

    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once_with(mock_user)