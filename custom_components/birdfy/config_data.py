"""Pure configuration helpers for Birdfy."""

from __future__ import annotations

import hashlib
import re
from typing import Any, Mapping
from urllib.parse import parse_qs, urlsplit

from .const import (
    CONF_PASSWORD,
    CONF_RECAP_UUID,
    CONF_USERNAME,
    CONF_UUID,
)


def password_digest(password: str) -> str:
    """Return the MD5 digest required by the Netvue login API."""
    if re.fullmatch(r"[0-9a-fA-F]{32}", password):
        return password.lower()
    return hashlib.md5(  # noqa: S324 - required by the remote API
        password.encode(),
        usedforsecurity=False,
    ).hexdigest()


def recap_uuid_from_share_input(value: str) -> str:
    """Accept a raw Recap UUID or extract it from a Birdfy share URL."""
    value = value.strip()
    if not value or re.fullmatch(r"[A-Za-z0-9._~-]+", value):
        return value

    url = urlsplit(value)
    if url.scheme != "https" or url.netloc.lower() != "recap.birdfy.com":
        raise ValueError("Expected a Birdfy Recap share URL")

    uuids = parse_qs(url.query, keep_blank_values=True).get("uuid", [])
    if len(uuids) != 1 or not re.fullmatch(r"[A-Za-z0-9._~-]+", uuids[0]):
        raise ValueError("Expected one Recap UUID in the share URL")
    return uuids[0]


def runtime_configuration_signature(
    data: Mapping[str, Any],
) -> tuple[str, str, str, str]:
    """Return fields whose change requires a config-entry reload."""
    return (
        str(data.get(CONF_USERNAME) or ""),
        str(data.get(CONF_PASSWORD) or ""),
        str(data.get(CONF_UUID) or ""),
        str(data.get(CONF_RECAP_UUID) or ""),
    )
