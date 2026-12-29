"""Tests for reminders to replace old Birdfy Monthly Recap links."""

from datetime import datetime
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.birdfy.api import BirdfyRecapApiError
from custom_components.birdfy.const import CONF_RECAP_UUID, DOMAIN
from custom_components.birdfy.coordinator import BirdfyRecapCoordinator
from custom_components.birdfy.recap_reminder import async_update_recap_reminder

REMINDER_MODULE = "custom_components.birdfy.recap_reminder"
ENTRY_ID = "birdfy-entry"


class RecapReminderTest(unittest.TestCase):
    """Track one reminder per config entry after each report's grace period."""

    def test_reminder_uses_grace_period_and_stays_open_across_rollover(self) -> None:
        """A missing December report becomes overdue January 8, not January 1."""
        for today, report, overdue in (
            ("2027-01-07", "2026-11-30", False),
            ("2027-01-08", "2026-11-30", True),
            ("2027-02-01", "2026-11-30", True),
            ("2027-01-08", "2026-12-31", False),
            ("2027-01-08", "2027-01-04", False),
        ):
            with (
                self.subTest(today=today, report=report),
                patch(
                    f"{REMINDER_MODULE}.dt_util.now",
                    return_value=datetime.fromisoformat(today),
                ),
                patch(f"{REMINDER_MODULE}.ir") as registry,
            ):
                hass = MagicMock()
                async_update_recap_reminder(hass, ENTRY_ID, report)
                if overdue:
                    registry.async_create_issue.assert_called_once()
                    args, kwargs = registry.async_create_issue.call_args
                    self.assertEqual(args, (hass, DOMAIN, f"stale_recap_{ENTRY_ID}"))
                    self.assertEqual(
                        kwargs["translation_placeholders"], {"report_date": report}
                    )
                    registry.async_delete_issue.assert_not_called()
                else:
                    registry.async_create_issue.assert_not_called()
                    registry.async_delete_issue.assert_called_once_with(
                        hass, DOMAIN, f"stale_recap_{ENTRY_ID}"
                    )

    def test_unknown_report_date_does_not_change_existing_reminder(self) -> None:
        """Do not infer a report month from a missing, invalid, or future date."""
        with (
            patch(f"{REMINDER_MODULE}.dt_util.now", return_value=datetime(2026, 12, 29)),
            patch(f"{REMINDER_MODULE}.ir") as registry,
        ):
            for report in (None, "not-a-date", "2027-01-01", 0):
                async_update_recap_reminder(MagicMock(), ENTRY_ID, report)
            registry.async_create_issue.assert_not_called()
            registry.async_delete_issue.assert_not_called()


class RecapCoordinatorReminderTest(unittest.IsolatedAsyncioTestCase):
    """Use only the current Recap link's successful polls."""

    async def test_successful_report_drives_reminder(self) -> None:
        """A refresh checks the report date, while a failed or superseded poll does not."""
        hass = MagicMock()
        entry = MagicMock(entry_id=ENTRY_ID, data={CONF_RECAP_UUID: "old-share"})
        api = MagicMock(
            async_get_recap=AsyncMock(return_value={"statisticsDate": "2026-11-30"})
        )
        with (
            patch("custom_components.birdfy.coordinator.DataUpdateCoordinator.__init__"),
            patch(
                "custom_components.birdfy.coordinator.async_update_recap_reminder"
            ) as update,
        ):
            coordinator = BirdfyRecapCoordinator(hass, api, entry)
            coordinator.hass = hass
            result = await coordinator._async_update_data()
            self.assertEqual(result["statistics_date"], "2026-11-30")
            update.assert_called_once_with(hass, ENTRY_ID, "2026-11-30")

            entry.data = {CONF_RECAP_UUID: "new-share"}
            await coordinator._async_update_data()
            api.async_get_recap.side_effect = BirdfyRecapApiError("Unavailable")
            with self.assertRaises(UpdateFailed):
                await coordinator._async_update_data()
            self.assertEqual(update.call_count, 1)
