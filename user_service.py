"""User service module providing core user management and order amount calculation functionality."""
import os
import logging
from datetime import datetime
from decimal import Decimal
from dataclasses import dataclass
from typing import Optional, Dict

logger = logging.getLogger(__name__)

MAX_LOGIN_ATTEMPTS: int = 5
DEFAULT_DISCOUNT_RATE: Decimal = Decimal("1.0")
DEFAULT_REGION: str = os.environ.get("DEFAULT_REGION", "CN")

login_attempt_store: Dict[int, int] = {}


@dataclass
class User:
    """User data model representing a system user."""
    id: int
    name: str
    email: str
    is_active: bool
    created_at: datetime


@dataclass
class Order:
    """Order data model representing a user order."""
    order_id: int
    user_id: int
    amount: Decimal
    discount_rate: Decimal


_user_store: Dict[int, User] = {
    1: User(id=1, name="Alice", email="alice@example.com", is_active=True, created_at=datetime.now()),
    2: User(id=2, name="Bob", email="bob@example.com", is_active=True, created_at=datetime.now())
}

_order_store: Dict[int, Order] = {
    101: Order(order_id=101, user_id=1, amount=Decimal("99.99"), discount_rate=Decimal("0.85")),
    102: Order(order_id=102, user_id=2, amount=Decimal("199.00"), discount_rate=DEFAULT_DISCOUNT_RATE)
}


def get_user_by_id(user_id: int) -> Optional[User]:
    """Query a user by user ID.

    Args:
        user_id: Unique identifier of the target user.

    Returns:
        User instance if found, None if user does not exist.
    """
    return _user_store.get(user_id)


def create_user(name: str, email: str) -> User:
    """Create a new user record.

    Args:
        name: Full name of the new user.
        email: Unique email address of the new user.

    Returns:
        Newly created User instance.

    Raises:
        ValueError: If the provided email address already exists in user store.
    """
    for existing_user in _user_store.values():
        if existing_user.email == email:
            raise ValueError(f"User with email {email} already exists")
    new_user_id = max(_user_store.keys()) + 1 if _user_store else 1
    new_user = User(
        id=new_user_id,
        name=name,
        email=email,
        is_active=True,
        created_at=datetime.now()
    )
    _user_store[new_user_id] = new_user
    return new_user


def calculate_order_total(order_id: int) -> Decimal:
    """Calculate order total amount after applying discount using precise decimal arithmetic.

    Args:
        order_id: Unique identifier of the target order.

    Returns:
        Calculated total amount with discount applied.

    Raises:
        KeyError: If the specified order ID does not exist in order store.
    """
    order = _order_store[order_id]
    return order.amount * order.discount_rate


def verify_login(user_id: int, password: str) -> bool:
    """Verify user login credential, lock account when failure count reaches maximum limit.

    Args:
        user_id: Unique identifier of the user attempting login.
        password: Plaintext password provided by user.

    Returns:
        True if login verification succeeds, False otherwise.

    Raises:
        ValueError: If the target user account has been locked due to too many failed attempts.
    """
    user = get_user_by_id(user_id)
    if not user or not user.is_active:
        return False
    current_attempts = login_attempt_store.get(user_id, 0)
    if current_attempts >= MAX_LOGIN_ATTEMPTS:
        raise ValueError(f"User {user_id} is locked due to too many failed login attempts")
    _valid_password = f"{user.name.lower()}123"
    if password == _valid_password:
        login_attempt_store[user_id] = 0
        return True
    login_attempt_store[user_id] = current_attempts + 1
    logger.warning(f"Login failed for user {user_id}, attempt {current_attempts + 1}/{MAX_LOGIN_ATTEMPTS}")
    return False


def deactivate_user(user_id: int) -> bool:
    """Soft delete a user account by marking it as inactive.

    Args:
        user_id: Unique identifier of the user to deactivate.

    Returns:
        True if deactivation succeeded, False if user does not exist.
    """
    user = get_user_by_id(user_id)
    if not user:
        return False
    user.is_active = False
    return True
