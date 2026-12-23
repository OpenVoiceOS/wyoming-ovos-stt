"""The server process, with OPM plugins, driven by the ``wyoming`` client.

The events are the ones of the speech-to-text entity of Home Assistant.
"""

import asyncio
import json
import socket
import subprocess
import sys

from wyoming.asr import Transcribe
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncTcpClient
from wyoming.info import Describe, Info

SECOND = b"\x01\x00" * 16000


async def transcribe(port, language=None, audio=SECOND):
    async with AsyncTcpClient("127.0.0.1", port, read_timeout=20) as client:
        await client.write_event(Transcribe(language=language).event())
        await client.write_event(AudioStart(rate=16000, width=2, channels=1).event())
        for start in range(0, len(audio), 2048):
            await client.write_event(AudioChunk(
                rate=16000, width=2, channels=1, audio=audio[start:start + 2048]).event())
        await client.write_event(AudioStop().event())
        event = await client.read_event()
        return event.type, event.data


async def test_requested_language_reaches_the_plugin(start_server):
    port = start_server("--plugin-name", "fake-stt", config={"lang": "en-US"})
    kind, data = await transcribe(port, "pt-PT")
    assert (kind, data["language"]) == ("transcript", "pt-PT")
    assert data["text"] == "lang=pt-PT seconds=1.0 concurrent=1"


async def test_no_or_auto_language_leaves_the_choice_to_the_plugin(start_server):
    port = start_server("--plugin-name", "fake-stt", config={"lang": "en-US"})
    for language in (None, "auto"):
        kind, data = await transcribe(port, language)
        assert kind == "transcript"
        assert data == {"text": "lang=None seconds=1.0 concurrent=1"}


async def test_plugin_without_a_result_gives_an_empty_transcript(start_server):
    config = {"lang": "en-US", "stt": {"fake-stt": {"returns_none": True}}}
    port = start_server("--plugin-name", "fake-stt", config=config)
    assert await transcribe(port) == ("transcript", {"text": ""})


async def test_plugin_error_reaches_the_client(start_server):
    config = {"lang": "en-US", "stt": {"fake-stt": {"fails": True}}}
    port = start_server("--plugin-name", "fake-stt", config=config)
    assert await transcribe(port) == (
        "error", {"text": "the plugin failed", "code": "ConnectionRefusedError"})


async def test_no_audio_gives_an_empty_transcript(start_server):
    port = start_server("--plugin-name", "fake-stt", config={"lang": "en-US"})
    assert await transcribe(port, audio=b"") == ("transcript", {"text": ""})


async def test_plugin_never_runs_twice_at_once(start_server):
    port = start_server("--plugin-name", "fake-stt", config={"lang": "en-US"})
    results = await asyncio.gather(*(transcribe(port) for _ in range(4)))
    assert [data["text"] for _, data in results] == ["lang=None seconds=1.0 concurrent=1"] * 4


async def test_streaming_plugin_gets_the_audio(start_server):
    port = start_server("--plugin-name", "fake-streaming-stt", config={"lang": "en-US"})
    _, data = await transcribe(port, "pt-PT")
    assert data["text"] == "lang=pt-PT seconds=1.0"


async def test_streaming_plugin_error_reaches_the_client(start_server):
    port = start_server("--plugin-name", "fake-streaming-stt", config={"lang": "en-US"})
    assert await transcribe(port, audio=SECOND[:16000]) == (
        "error", {"text": "the stream failed", "code": "ConnectionRefusedError"})
    assert await transcribe(port, audio=SECOND[:8000]) == (
        "error", {"text": "finalize failed", "code": "ValueError"})
    # the next request has a stream of its own
    kind, data = await transcribe(port, "pt-PT")
    assert (kind, data["text"]) == ("transcript", "lang=pt-PT seconds=1.0")


async def test_info_offers_the_languages_of_the_plugin(start_server):
    port = start_server("--plugin-name", "fake-stt", config={"lang": "en-US"})
    async with AsyncTcpClient("127.0.0.1", port, read_timeout=20) as client:
        await client.write_event(Describe().event())
        info = Info.from_event(await client.read_event())
    assert info.asr[0].models[0].languages == ["en-US", "pt-PT"]


def test_stdio_carries_only_events(server_env):
    result = subprocess.run(
        [sys.executable, "-m", "wyoming_ovos_stt", "--uri", "stdio://", "--plugin-name", "fake-stt"],
        input=b'{"type": "describe"}\n', capture_output=True, timeout=60,
        env=server_env({"lang": "en-US"}),
    )
    header, _, data = result.stdout.partition(b"\n")
    assert json.loads(header)["type"] == "info"
    assert json.loads(data)["asr"][0]["name"] == "fake-stt"


def test_a_missing_plugin_stops_the_start_with_its_name(server_env):
    result = subprocess.run(
        [sys.executable, "-m", "wyoming_ovos_stt", "--uri", "tcp://127.0.0.1:1",
         "--plugin-name", "no-such-plugin"],
        capture_output=True, text=True, timeout=60, env=server_env({"lang": "en-US"}),
    )
    assert result.returncode == 1
    assert result.stderr.splitlines()[-1].startswith(
        "The STT plugin no-such-plugin is not installed. Installed: ")
    assert "fake-stt" in result.stderr.splitlines()[-1]


def test_a_port_in_use_stops_the_start_with_the_address(server_env):
    with socket.create_server(("127.0.0.1", 0)) as other:
        uri = f"tcp://127.0.0.1:{other.getsockname()[1]}"
        result = subprocess.run(
            [sys.executable, "-m", "wyoming_ovos_stt", "--plugin-name", "fake-stt", "--uri", uri],
            env=server_env({"lang": "en-US"}), capture_output=True, text=True, timeout=60)
    assert result.returncode == 1
    assert result.stderr.splitlines()[-1].startswith(f"Cannot listen on {uri}: ")
    assert "Traceback" not in result.stderr


def test_an_address_of_another_computer_is_named_as_the_reason(server_env):
    result = subprocess.run(
        [sys.executable, "-m", "wyoming_ovos_stt", "--plugin-name", "fake-stt", "--uri", "tcp://192.0.2.1:17891"],
        env=server_env({"lang": "en-US"}), capture_output=True, text=True, timeout=60)
    assert result.returncode == 1
    assert result.stderr.splitlines()[-1].startswith("Cannot listen on tcp://192.0.2.1:17891: could not bind")
