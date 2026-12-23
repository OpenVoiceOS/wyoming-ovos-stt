#!/usr/bin/env python3
import argparse
import asyncio
import logging
import os
import signal
import sys
from typing import TextIO

from ovos_config import Configuration
from ovos_plugin_manager.stt import OVOSSTTFactory, find_stt_plugins
from wyoming.info import AsrModel, AsrProgram, Attribution, Info
from wyoming.server import AsyncServer

from wyoming_ovos_stt.handler import STTAPIEventHandler
from wyoming_ovos_stt.version import __version__

_LOGGER = logging.getLogger(__name__)

_ATTRIBUTION = Attribution(
    name="OpenVoiceOS", url="https://github.com/OpenVoiceOS/ovos-plugin-manager"
)

def _reserve_stdout() -> TextIO:
    """Return stdout, and point file descriptor 1 at stderr.

    The OVOS logger and some plugins print to stdout, where ``stdio://`` sends its events.
    """
    events = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)
    return events


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--plugin-name",
        required=True,
        help="OVOS STT plugin to load (matches 'module' in mycroft.conf)",
    )
    parser.add_argument("--uri", required=True, help="unix:// or tcp://")
    parser.add_argument("--debug", action="store_true", help="Log DEBUG messages")
    parser.add_argument(
        "--log-format", default=logging.BASIC_FORMAT,
        help="Format for log messages",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=__version__,
        help="Print version and exit",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format=args.log_format,
    )
    _LOGGER.debug(args)

    stdout = sys.stdout
    events = _reserve_stdout() if args.uri.startswith("stdio:") else stdout

    cfg = Configuration().get("stt", {}).get(args.plugin_name, {})
    lang = cfg.get("lang") or Configuration().get("lang")
    installed = find_stt_plugins()
    if args.plugin_name not in installed:
        sys.exit(f"The STT plugin {args.plugin_name} is not installed. "
                 f"Installed: {', '.join(sorted(installed)) or 'none'}")
    stt = OVOSSTTFactory.create(
        {"module": args.plugin_name, args.plugin_name: cfg}
    )
    languages = sorted(stt.available_languages or [lang])

    wyoming_info = Info(
        asr=[
            AsrProgram(
                name=args.plugin_name,
                description="STT via OpenVoiceOS plugins",
                attribution=_ATTRIBUTION,
                installed=True,
                version=__version__,
                supports_transcript_streaming=False,
                models=[
                    AsrModel(
                        name=args.plugin_name,
                        description=f"OVOS STT Plugin: {args.plugin_name}",
                        attribution=_ATTRIBUTION,
                        installed=True,
                        languages=languages,
                        version=__version__,
                    )
                ],
            )
        ],
    )

    server = AsyncServer.from_uri(args.uri)
    _LOGGER.info("Starting on %s", args.uri)

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.ensure_future(server.stop()))

    stt_lock = asyncio.Lock()

    def make_handler(reader, writer) -> STTAPIEventHandler:
        sys.stdout = stdout
        return STTAPIEventHandler(wyoming_info, stt, stt_lock, reader, writer)

    # wyoming opens sys.stdout for stdio:// before it makes the handler
    sys.stdout = events
    try:
        await server.run(make_handler)
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    except ConnectionError:
        pass  # the client of stdio:// left
    except OSError as error:
        sys.exit(f"Cannot listen on {args.uri}: {error.strerror or error}")


def run() -> None:
    asyncio.run(main())


if __name__ == "__main__":
    run()
