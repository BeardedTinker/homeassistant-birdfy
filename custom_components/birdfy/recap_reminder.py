"""Remind users when the configured Birdfy Recap report is out of date."""

from datetime import date, timedelta

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from .const import DOMAIN

ISSUE_KEY = "stale_recap"
RECAP_GRACE_DAYS = 7


@callback
def async_update_recap_reminder(
    hass: HomeAssistant, entry_id: str, statistics_date: object
) -> None:
    """Update the reminder only when a report date was successfully read."""
    if not isinstance(statistics_date, str):
        return
    try:
        report_date = date.fromisoformat(statistics_date)
    except ValueError:
        return

    today = dt_util.now().date()
    if report_date > today:
        return

    # Give last month's report seven days to appear without clearing older reminders.
    expected_month = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
    if today.day <= RECAP_GRACE_DAYS:
        expected_month = (expected_month - timedelta(days=1)).replace(day=1)

    if report_date >= expected_month:
        async_clear_recap_reminder(hass, entry_id)
        return

    ir.async_create_issue(
        hass,
        DOMAIN,
        f"{ISSUE_KEY}_{entry_id}",
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_KEY,
        translation_placeholders={"report_date": report_date.isoformat()},
    )


@callback
def async_clear_recap_reminder(hass: HomeAssistant, entry_id: str) -> None:
    """Remove the reminder when the report is current or Recap is disabled."""
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_KEY}_{entry_id}")
