import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import voicelink
from cogs.listeners import Listeners


class StartNodesTests(unittest.IsolatedAsyncioTestCase):
    async def test_start_nodes_retries_until_node_connects(self):
        bot = SimpleNamespace(loop=Mock())

        listener = Listeners.__new__(Listeners)
        listener.bot = bot
        listener.voicelink = SimpleNamespace(create_node=AsyncMock())
        listener.voicelink.create_node.side_effect = [
            voicelink.NodeConnectionFailure("not ready"),
            object(),
        ]

        fake_settings = SimpleNamespace(nodes={
            "DEFAULT": {
                "host": "lavalink",
                "port": 2333,
                "password": "pw",
                "identifier": "DEFAULT",
                "secure": False,
            }
        })
        fake_logger = Mock()

        with patch("cogs.listeners.func.settings", fake_settings, create=True), \
             patch("cogs.listeners.func.logger", fake_logger, create=True), \
             patch("cogs.listeners.asyncio.sleep", new=AsyncMock()) as sleep_mock:
            await listener.start_nodes()

        self.assertEqual(listener.voicelink.create_node.await_count, 2)
        sleep_mock.assert_awaited()
        fake_logger.info.assert_called()


if __name__ == "__main__":
    unittest.main()
