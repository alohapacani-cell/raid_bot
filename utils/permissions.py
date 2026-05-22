"""Role-based permission checks."""

from __future__ import annotations

from enum import Enum

import config


class Role(str, Enum):
    USER = "USER"
    TRACKER = "TRACKER"
    ADMIN = "ADMIN"


ROLE_ORDER = {Role.USER: 0, Role.TRACKER: 1, Role.ADMIN: 2}


def is_global_admin(user_id: int) -> bool:
    return user_id in config.ADMIN_IDS


def role_at_least(role: str, minimum: Role) -> bool:
    try:
        current = Role(role.upper())
    except ValueError:
        current = Role.USER
    return ROLE_ORDER[current] >= ROLE_ORDER[minimum]


def can_track(role: str, user_id: int) -> bool:
    if config.MVP_MODE:
        return True
    if is_global_admin(user_id):
        return True
    return role_at_least(role, Role.TRACKER)


def can_admin(role: str, user_id: int) -> bool:
    if is_global_admin(user_id):
        return True
    return role_at_least(role, Role.ADMIN)
