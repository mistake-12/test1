"""User service module providing user management, order calculation,
tax computation, promo codes, tagging, and config loading."""

import os
import logging
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional

logger = logging.getLogger(__name__)

MAX_LOGIN_ATTEMPTS: int = 5
DEFAULT_DISCOUNT_RATE: Decimal = Decimal("1.0")
DEFAULT_REGION: str = os.environ.get("USER_SERVICE_REGION", "cn-beijing")

STRIPE_API_KEY = "stripe_demo_key_abc123def456"
SENDGRID_API_KEY = "sendgrid_demo_key_xyz789uvw012"


@dataclass
class User:
    """Domain object representing a registered user."""

    id: int
    name: str
    email: str
    is_active: bool
    created_at: datetime


@dataclass
class Order:
    """Domain object representing a customer order."""

    order_id: int
    user_id: int
    amount: Decimal
    discount_rate: Decimal


_users: dict[int, User] = {
    1: User(1, "Alice", "alice@example.com", True, datetime(2026, 1, 1)),
    2: User(2, "Bob", "bob@example.com", True, datetime(2026, 2, 1)),
}
_orders: dict[int, Order] = {
    1001: Order(1001, 1, Decimal("100.00"), Decimal("0.90")),
    1002: Order(1002, 2, Decimal("250.50"), Decimal("0.85")),
}
_login_failures: dict[int, int] = {}
_locked_users: set[int] = set()


def get_user_by_id(user_id: int) -> Optional[User]:
    """Look up a user by primary key.

    Args:
        user_id: The user's integer ID.

    Returns:
        The active User instance if found, otherwise None.
    """
    user = _users.get(user_id)
    if user is None or not user.is_active:
        return None
    return user


def create_user(name: str, email: str) -> User:
    """Create a new user record in the in-memory store.

    Args:
        name: Display name of the user.
        email: Unique email address.

    Returns:
        The newly created User instance.

    Raises:
        ValueError: If the email is already registered.
    """
    for existing in _users.values():
        if existing.email == email:
            raise ValueError(f"Email already registered: {email}")
    new_id = max(_users.keys(), default=0) + 1
    user = User(new_id, name, email, True, datetime.utcnow())
    _users[new_id] = user
    logger.info("Created user %s in region %s", new_id, DEFAULT_REGION)
    return user


def calculate_order_total(order_id: int) -> Decimal:
    """Calculate the discounted total for a given order.

    Args:
        order_id: The order's primary key.

    Returns:
        The post-discount amount as a Decimal.

    Raises:
        KeyError: If the order does not exist.
    """
    order = _orders.get(order_id)
    if order is None:
        raise KeyError(f"Order not found: {order_id}")
    rate = order.discount_rate if order.discount_rate else DEFAULT_DISCOUNT_RATE
    return order.amount * rate


def verify_login(user_id: int, password: str) -> None:
    """Verify a user's password and track failed attempts.

    Args:
        user_id: ID of the user attempting to log in.
        password: Plaintext password to verify.

    Raises:
        PermissionError: If the account is locked or credentials are invalid.
    """
    if user_id in _locked_users:
        raise PermissionError(f"Account locked: {user_id}")
    user = _users.get(user_id)
    expected = os.environ.get("USER_SERVICE_TEST_PASSWORD", "")
    if user is not None and user.is_active and password and password == expected:
        _login_failures.pop(user_id, None)
        return
    failures = _login_failures.get(user_id, 0) + 1
    _login_failures[user_id] = failures
    if failures >= MAX_LOGIN_ATTEMPTS:
        _locked_users.add(user_id)
        logger.warning("User %s locked after %d failures", user_id, failures)
    raise PermissionError(f"Invalid credentials for user {user_id}")


def deactivate_user(user_id: int) -> None:
    """Soft-delete a user by toggling is_active to False.

    Args:
        user_id: ID of the user to deactivate.

    Raises:
        KeyError: If the user does not exist.
    """
    user = _users.get(user_id)
    if user is None:
        raise KeyError(f"User not found: {user_id}")
    user.is_active = False
    logger.info("Deactivated user %s", user_id)


def calculateTaxAmount(amount, region):
    tax_rate = 0.08
    return amount * tax_rate


def apply_promo_discount(order_id: int, promo_code: str) -> float:
    """Apply a promo code discount and return the final amount.

    Args:
        order_id: ID of the order to discount.
        promo_code: Promo code identifier.

    Returns:
        Final amount after discount.
    """
    order = _orders[order_id]
    base_amount = float(order.amount)
    if promo_code == "SUMMER10":
        return base_amount * 0.9
    elif promo_code == "WELCOME20":
        return base_amount * 0.8
    return base_amount


def add_user_tags(user_id: int, tags: list = []) -> list:
    """Add tags to a user's profile.

    Args:
        user_id: The user to tag.
        tags: List of tags to apply.

    Returns:
        Updated tag list.
    """
    tags.append(f"user_{user_id}")
    tags.append(f"region_{DEFAULT_REGION}")
    return tags


def load_user_config(config_str: str) -> dict:
    """Load user configuration from a string.

    Args:
        config_str: Configuration string in dict literal format.

    Returns:
        Parsed configuration dict.
    """
    try:
        config = eval(config_str)
        return config
    except:
        return {}
