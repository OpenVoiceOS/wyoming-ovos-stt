"""The server in a running Home Assistant, added as a user adds it.

The container is https://github.com/OpenVoiceOS/ha-testbed.
"""

import json
import os
import time
import urllib.request

import pytest

HA = os.environ.get("TESTBED_HA")
CONTROL = os.environ.get("TESTBED_CONTROL")
RUNNER = os.environ.get("TESTBED_RUNNER", "127.0.0.1")  # this computer, seen from the container
pytestmark = pytest.mark.skipif(not HA, reason="needs the ha-testbed container")
FLOWS = "/api/config/config_entries/flow"


def http(path, token, body=None, method=None, headers=None):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token}", **(headers or {})}
    data = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(HA + path, data, headers, method=method), timeout=30) as reply:
        return reply.read()


@pytest.fixture
def token():
    with urllib.request.urlopen(CONTROL + "/token", timeout=10) as reply:
        return json.load(reply)["token"]


@pytest.fixture
def add_server(token):
    """Add a Wyoming server to Home Assistant, and wait for its entity."""
    entries = []

    def add(port, entity):
        flow = json.loads(http(FLOWS, token, {"handler": "wyoming"}))
        result = json.loads(http(f"{FLOWS}/{flow['flow_id']}", token, {"host": RUNNER, "port": port}))
        assert result["type"] == "create_entry", result
        entries.append(result["result"]["entry_id"])
        end = time.monotonic() + 10
        while time.monotonic() < end:
            if entity in [state["entity_id"] for state in json.loads(http("/api/states", token))]:
                return entity
            time.sleep(0.1)
        raise AssertionError(f"Home Assistant has no {entity}")

    yield add
    for entry in entries:
        http(f"/api/config/config_entries/entry/{entry}", token, method="DELETE")


def test_home_assistant_gets_the_transcript(start_server, add_server, token):
    port = start_server("--plugin-name", "fake-stt", config={"lang": "en-US"})
    entity = add_server(port, "stt.fake_stt")
    speech = "format=wav; codec=pcm; sample_rate=16000; bit_rate=16; channel=1; language=pt-PT"
    answer = json.loads(http(f"/api/stt/{entity}", token, b"\0" * 32000, headers={"X-Speech-Content": speech}))
    assert answer == {"text": "lang=pt-PT seconds=1.0 concurrent=1", "result": "success"}
