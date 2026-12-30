"""Tests for removing stale Birdfy devices through Home Assistant."""

import unittest
from unittest.mock import MagicMock

from homeassistant.helpers.device_registry import DeviceEntry

from custom_components.birdfy import async_remove_config_entry_device
from custom_components.birdfy.const import CONF_UUID, DOMAIN

ENTRY_ID = "birdfy-entry"


class DeviceRemovalTest(unittest.IsolatedAsyncioTestCase):
    """Allow removal of stale Highlights without touching other devices."""

    def setUp(self) -> None:
        self.entry = MagicMock(entry_id=ENTRY_ID, data={}, subentries={})
        self.coordinators = {}
        self.hass = MagicMock(
            data={DOMAIN: {ENTRY_ID: {"coordinators": self.coordinators}}}
        )

    async def can_remove(self, identifier: str, model: str = "Highlights API") -> bool:
        """Check the integration's approval for a registry device."""
        device = DeviceEntry(
            config_entry_id=ENTRY_ID,
            identifiers={(DOMAIN, identifier)},
            model=model,
        )
        return await async_remove_config_entry_device(self.hass, self.entry, device)

    async def test_only_stale_highlights_are_removable(self) -> None:
        """Protect the feeder and recap even after Highlights are gone."""
        self.assertTrue(await self.can_remove(ENTRY_ID))
        self.assertTrue(await self.can_remove(f"{ENTRY_ID}_removed-range"))
        self.assertFalse(await self.can_remove(f"{ENTRY_ID}_feeder", "Q07"))
        self.assertFalse(await self.can_remove(f"{ENTRY_ID}_recap", "Recap API"))
        self.assertFalse(await self.can_remove("other-entry_removed-range"))

    async def test_configured_highlights_are_protected(self) -> None:
        """Keep configured devices even if they have no running coordinator."""
        self.entry.data = {CONF_UUID: "highlight-share"}
        self.assertFalse(await self.can_remove(ENTRY_ID))

        self.entry.subentries = {"current-range": object()}
        self.assertTrue(await self.can_remove(ENTRY_ID))
        self.assertFalse(await self.can_remove(f"{ENTRY_ID}_current-range"))
        self.assertTrue(await self.can_remove(f"{ENTRY_ID}_removed-range"))

    async def test_running_highlights_are_protected_until_unloaded(self) -> None:
        """Do not remove devices in the interval before a config entry reload."""
        self.coordinators.update({"default": object(), "old-range": object()})
        self.assertFalse(await self.can_remove(ENTRY_ID))
        self.assertFalse(await self.can_remove(f"{ENTRY_ID}_old-range"))
