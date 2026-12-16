import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from voicelink.enums import RequestMethod
from voicelink.player import Player


class VoiceUpdateTests(unittest.IsolatedAsyncioTestCase):
    async def test_voice_payload_includes_channel_id(self):
        player = Player.__new__(Player)
        player._voice_state = {
            "sessionId": "session-id",
            "event": {
                "token": "voice-token",
                "endpoint": "voice.example.test:443",
            },
        }
        player._guild = SimpleNamespace(id=123, name="Test Guild")
        player.channel = SimpleNamespace(id=456)
        player._logger = Mock()
        player.send = AsyncMock()

        await player._dispatch_voice_update()

        player.send.assert_awaited_once_with(
            method=RequestMethod.PATCH,
            data={
                "voice": {
                    "token": "voice-token",
                    "endpoint": "voice.example.test:443",
                    "sessionId": "session-id",
                    "channelId": "456",
                }
            },
        )


if __name__ == "__main__":
    unittest.main()
