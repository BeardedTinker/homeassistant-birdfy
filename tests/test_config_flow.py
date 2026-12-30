"""Tests for changing Birdfy share links from the options form."""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

# Home Assistant installs its voluptuous compatibility layer on import.
from homeassistant.data_entry_flow import FlowResultType

from custom_components.birdfy.config_flow import OptionsFlowHandler
from custom_components.birdfy.const import CONF_RECAP_UUID, CONF_UUID


class OptionsFlowTest(unittest.IsolatedAsyncioTestCase):
    """Test the options form with Home Assistant's schema implementation."""

    def setUp(self) -> None:
        self.saved_links = {CONF_UUID: "old-highlights", CONF_RECAP_UUID: "old-recap"}
        self.entry = MagicMock(data=self.saved_links, subentries={})
        self.flow = OptionsFlowHandler()
        self.flow.hass = MagicMock()
        self.flow.handler = "birdfy-entry"
        manager = self.flow.hass.config_entries
        manager.async_get_known_entry.return_value = self.entry
        manager.async_entries.return_value = [self.entry]

    async def test_clearing_one_uuid_keeps_the_other(self) -> None:
        """A missing or explicitly empty field must not restore a saved UUID."""
        for cleared, retained in (
            (CONF_UUID, CONF_RECAP_UUID),
            (CONF_RECAP_UUID, CONF_UUID),
        ):
            for empty_value in ({}, {cleared: ""}):
                with self.subTest(cleared=cleared, submitted=empty_value):
                    form = await self.flow.async_step_init()
                    submission = form["data_schema"](
                        {retained: self.saved_links[retained], **empty_value}
                    )

                    with (
                        patch("custom_components.birdfy.config_flow.async_get_clientsession"),
                        patch(
                            "custom_components.birdfy.config_flow.BirdfyHighlightsApi.async_validate_uuid",
                            new_callable=AsyncMock,
                            return_value=True,
                        ),
                        patch(
                            "custom_components.birdfy.config_flow.BirdfyRecapApi.async_validate_uuid",
                            new_callable=AsyncMock,
                            return_value=True,
                        ),
                    ):
                        result = await self.flow.async_step_init(submission)

                    self.assertEqual(result["type"], FlowResultType.CREATE_ENTRY)
                    update = self.flow.hass.config_entries.async_update_entry
                    self.assertEqual(
                        update.call_args.kwargs["data"],
                        {retained: self.saved_links[retained]},
                    )

    async def test_uuid_suggestions_survive_opening_but_not_failed_clear(self) -> None:
        """Prefill saved links on open; preserve a blank after a validation error."""
        self.entry.subentries = {"date-range": object()}
        form = await self.flow.async_step_init()
        markers = {key.schema: key for key in form["data_schema"].schema}
        for key, value in self.saved_links.items():
            self.assertEqual(markers[key].description["suggested_value"], value)

        submission = form["data_schema"](
            {CONF_RECAP_UUID: self.saved_links[CONF_RECAP_UUID]}
        )
        retry = await self.flow.async_step_init(submission)

        self.assertEqual(retry["errors"], {"base": "uuid_required_for_subentries"})
        markers = {key.schema: key for key in retry["data_schema"].schema}
        self.assertEqual(markers[CONF_UUID].description["suggested_value"], "")
        self.assertEqual(
            markers[CONF_RECAP_UUID].description["suggested_value"],
            self.saved_links[CONF_RECAP_UUID],
        )
        self.flow.hass.config_entries.async_update_entry.assert_not_called()

    async def test_recap_share_link_saves_only_uuid(self) -> None:
        """Validate a pasted link using its UUID and store only that identifier."""
        form = await self.flow.async_step_init()
        submission = form["data_schema"](
            {CONF_RECAP_UUID: "https://recap.birdfy.com/?uuid=new-recap"}
        )
        with (
            patch("custom_components.birdfy.config_flow.async_get_clientsession"),
            patch("custom_components.birdfy.config_flow.BirdfyRecapApi") as api,
        ):
            api.return_value.async_validate_uuid = AsyncMock(return_value=True)
            result = await self.flow.async_step_init(submission)

        self.assertEqual(result["type"], FlowResultType.CREATE_ENTRY)
        self.assertEqual(api.call_args.args[0], "new-recap")
        update = self.flow.hass.config_entries.async_update_entry
        self.assertEqual(update.call_args.kwargs["data"], {CONF_RECAP_UUID: "new-recap"})

    async def test_wrong_share_link_marks_recap_field(self) -> None:
        """An invalid Recap link is reported on the field and not requested or saved."""
        with (
            patch("custom_components.birdfy.config_flow.async_get_clientsession"),
            patch("custom_components.birdfy.config_flow.BirdfyRecapApi") as api,
        ):
            result = await self.flow.async_step_init(
                {CONF_RECAP_UUID: "https://highlight.birdfy.com/?uuid=new-recap"}
            )

        self.assertEqual(result["errors"], {CONF_RECAP_UUID: "invalid_recap_uuid"})
        api.assert_not_called()
        self.flow.hass.config_entries.async_update_entry.assert_not_called()
