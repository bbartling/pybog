"""Station credentials from environment variables or a prompt — never argv, never logs."""

from __future__ import annotations

import getpass
import os


def station_user(*, env_user: str = "PYBOG_STATION_USER") -> str:
    value = os.environ.get(env_user, "").strip()
    if not value:
        raise ValueError(
            f"station user not set; export {env_user} or run interactively to be prompted"
        )
    return value


def station_password(
    *,
    env_password: str = "PYBOG_STATION_PASSWORD",
    prompt: bool = True,
) -> str:
    value = os.environ.get(env_password, "")
    if value:
        return value
    if not prompt:
        raise ValueError(f"station password not set; export {env_password}")
    return getpass.getpass("Niagara station password: ")