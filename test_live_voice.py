"""Simulated incremental dictation. No microphone, model, sockets or real typing."""
import asyncio
from pathlib import Path
import sys
from unittest.mock import AsyncMock, Mock
from live_voice import LiveWords, adapt


def scenario(*results):
    voice = Mock(decode_lock=asyncio.Lock(), type_text=AsyncMock(), dcfg={"trailing_space": True})
    voice._speech.side_effect = lambda samples: samples
    voice.parakeet.decode.side_effect = results
    chunks = []
    take = {"speech": [], "level": []}
    live = LiveWords(voice, chunks, take, list, lambda: True)

    async def feed(n, speech=True):
        for _ in range(n):
            chunks.append(1)
            take["speech"].append(speech)
            take["level"].append(0.1)
            live.poll()
            if live.job:
                await live.job

    def typed():
        return "".join(call.args[0] for call in voice.type_text.await_args_list)
    return live, feed, typed


async def test():
    live, feed, typed = scenario("Write a test", "Write a better test", "Write a better test.")
    await feed(9)
    assert typed() == ""
    await feed(8)
    assert typed() == "Write a"
    await live.finish()
    assert typed() == "Write a better test. "

    live, feed, typed = scenario("Short phrase.", "Short phrase.", "Next phrase.")
    await feed(9)
    await feed(8, False)
    assert typed() == "Short phrase."
    await feed(3)
    await live.finish()
    assert typed() == "Short phrase. Next phrase. "

    live, feed, typed = scenario("One two", "One two three", "Other words")
    await feed(17)
    await live.finish()
    assert live.cancelled and typed() == "One two"
    live.voice.chime.assert_called_once_with("cancel")

    live, feed, typed = scenario("Never send")
    await feed(4)
    live.cancelled = True
    await live.finish()
    assert typed() == ""

    live, feed, typed = scenario("Never send")
    live.allowed = lambda: False
    await feed(4)
    await live.finish()
    assert typed() == ""

    live, feed, typed = scenario("Xbox, stop", "Xbox, stop listening.", "Xbox, stop listening.")
    live.voice.take = live.take
    live.voice.stop_dictation = Mock()
    await feed(17)
    await feed(8, False)
    assert typed() == "" and live.stopped and not live.voice.wake_enabled
    live.voice.stop_dictation.assert_called_once()
    await live.finish()
    assert typed() == ""

    live, feed, typed = scenario("Please stop listening.")
    await feed(5)
    await live.finish()
    assert typed() == "Please stop listening. "

    live, feed, typed = scenario("Turn on lights.")
    await feed(5)
    await live.finish()
    assert typed() == "Turn on lights. "


if __name__ == "__main__":
    data = (Path(sys.argv[1]) / "voice/ft-voiced").read_bytes()
    assert adapt(data + b" ") is None
    compile(adapt(data), "ft-voiced", "exec")
    asyncio.run(test())
    print("Incremental voice simulations passed")
