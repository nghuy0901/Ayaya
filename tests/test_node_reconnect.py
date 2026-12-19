import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import aiohttp

from voicelink.ipc.methods import initPlayer
from voicelink.pool import Node


def make_player(current=None):
    return SimpleNamespace(
        _voice_state={"sessionId": "s", "event": {}},
        _last_position=5000,
        _last_update=0,
        current=current,
        is_paused=False,
        is_ipc_connected=True,
        _dispatch_voice_update=AsyncMock(),
        play=AsyncMock(),
        set_pause=AsyncMock(),
        do_next=AsyncMock(),
        teardown=AsyncMock(),
        send_ws=AsyncMock(),
    )


def make_node(player):
    node = Node.__new__(Node)
    node._players = {1: player}
    node._identifier = "DEFAULT"
    node._logger = Mock()
    node._available = True
    return node


class NodeReconnectTests(unittest.IsolatedAsyncioTestCase):
    async def test_skip_during_outage_still_advances_queue(self):
        # stop() cleared the current track, but the restarted node never sends TrackEndEvent.
        player = make_player(current=None)
        with patch("voicelink.pool.asyncio.sleep", AsyncMock()):
            await make_node(player).reconnect()
        player.do_next.assert_awaited_once()
        player.teardown.assert_not_awaited()

    async def test_current_track_is_resumed(self):
        player = make_player(current=SimpleNamespace(length=9000))
        with patch("voicelink.pool.asyncio.sleep", AsyncMock()):
            await make_node(player).reconnect()
        player.play.assert_awaited_once_with(track=player.current, start=5000)
        player.do_next.assert_not_awaited()

    async def test_every_kind_of_disconnect_reconnects_and_tells_dashboard(self):
        for kind in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
            with self.subTest(kind=kind):
                player = make_player()
                player.send_ws.side_effect = ConnectionError("dashboard is down too")
                node = make_node(player)
                node._websocket = SimpleNamespace(receive=AsyncMock(return_value=SimpleNamespace(type=kind)))

                async def connect():
                    node._available = True

                node.connect = AsyncMock(side_effect=connect)
                with patch("voicelink.pool.asyncio.sleep", AsyncMock()):
                    await node._listen()
                node.connect.assert_awaited_once()
                node._logger.exception.assert_not_called()
                payload = player.send_ws.await_args.args[0]
                self.assertEqual((payload["op"], payload["isConnected"]), ("playerUpdate", False))


class InitPlayerTests(unittest.IsolatedAsyncioTestCase):
    async def test_idle_player_is_not_reported_as_playing(self):
        tracks = [SimpleNamespace(track_id=str(i), requester=SimpleNamespace(id=1)) for i in range(3)]
        player = Mock(current=None, is_playing=False, is_connected=True)
        player.queue._queue, player.queue._position = tracks, 1
        player.channel.members = []
        player.filters.get_filters.return_value = []
        data = await initPlayer(player, Mock(), {"userId": 1})
        self.assertFalse(data["isPlaying"])
        self.assertEqual(data["currentQueuePosition"], 1)


if __name__ == "__main__":
    unittest.main()
