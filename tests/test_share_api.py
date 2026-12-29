"""Tests for safe logging and errors in the Birdfy share-link clients."""

import logging
import traceback
import unittest
from unittest.mock import AsyncMock, MagicMock

import aiohttp
from yarl import URL

from custom_components.birdfy.api import (
    BirdfyHighlightsApi,
    BirdfyHighlightsApiError,
    BirdfyRecapApi,
    BirdfyRecapApiError,
)

SHARE_UUID = "private-test-share"
CLIENTS = (
    (BirdfyHighlightsApi, "async_get_highlights", BirdfyHighlightsApiError),
    (BirdfyRecapApi, "async_get_recap", BirdfyRecapApiError),
)


class ShareApiTest(unittest.IsolatedAsyncioTestCase):
    """Keep the request UUID out of log records and visible tracebacks."""

    def setUp(self) -> None:
        self.session = MagicMock()
        self.response = MagicMock(status=200, headers={})
        self.response.json = AsyncMock(return_value={})
        self.session.get.return_value.__aenter__.return_value = self.response

    async def test_debug_logs_omit_uuid_but_requests_still_send_it(self) -> None:
        """Debug logging does not log the share request parameters."""
        for client, method, _ in CLIENTS:
            with (
                self.subTest(client=client.__name__),
                self.assertLogs("custom_components.birdfy.api", logging.DEBUG) as logs,
            ):
                await getattr(client(SHARE_UUID, self.session), method)()
                self.assertEqual(
                    self.session.get.call_args.kwargs["params"]["uuid"], SHARE_UUID
                )
                self.assertNotIn(SHARE_UUID, "\n".join(logs.output))

    async def test_http_errors_keep_status_without_url_or_exception_chain(self) -> None:
        """The HTTP status is helpful; the request URL and upstream text are private."""
        url = URL("https://example.test/share").with_query(uuid=SHARE_UUID)
        request = aiohttp.RequestInfo(url, "GET", headers={}, real_url=url)
        self.response.raise_for_status.side_effect = aiohttp.ClientResponseError(
            request, (), status=403, message=f"Denied {SHARE_UUID}"
        )

        for client, method, error in CLIENTS:
            with self.subTest(client=client.__name__):
                try:
                    await getattr(client(SHARE_UUID, self.session), method)()
                except error as exc:
                    self.assertIn("HTTP 403", str(exc))
                    self.assertNotIn(
                        SHARE_UUID, "".join(traceback.format_exception(exc))
                    )
                else:
                    self.fail("Expected a Birdfy share API error")

    async def test_api_error_message_is_not_forwarded(self) -> None:
        """Remote error responses can echo a share UUID even on HTTP success."""
        self.response.json.return_value = {"message": f"Unknown share: {SHARE_UUID}"}

        for client, method, error in CLIENTS:
            with self.subTest(client=client.__name__):
                with self.assertRaises(error) as raised:
                    await getattr(client(SHARE_UUID, self.session), method)()
                self.assertNotIn(SHARE_UUID, str(raised.exception))
