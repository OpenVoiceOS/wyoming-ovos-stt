import asyncio
import logging
import threading

from ovos_plugin_manager.templates.stt import STT, StreamingSTT
from ovos_plugin_manager.utils.audio import AudioData
from wyoming.asr import Transcribe, Transcript
from wyoming.audio import AudioChunk, AudioChunkConverter, AudioStop
from wyoming.error import Error
from wyoming.event import Event
from wyoming.info import Describe, Info
from wyoming.server import AsyncEventHandler

_LOGGER = logging.getLogger(__name__)

# the chunk size of the OVOS microphone plugins
_STREAM_CHUNK_BYTES = 4096


def _transcribe(stt: STT, audio: AudioData, language: str | None) -> str:
    """Run the plugin; blocking."""
    if isinstance(stt, StreamingSTT):
        # execute() of a streaming plugin ignores its arguments
        text = _transcribe_stream(stt, audio.frame_data, language)
    else:
        text = stt.execute(audio, language)
    return text or ""


def _transcribe_stream(stt: StreamingSTT, pcm: bytes, language: str | None) -> str | None:
    """Run a streaming plugin; raises what its thread raised."""
    errors = []
    excepthook = threading.excepthook

    def keep_error(args) -> None:
        if args.thread is stt.stream:
            errors.append(args.exc_value)
        excepthook(args)

    threading.excepthook = keep_error
    try:
        stt.stream_start(language)
        for start in range(0, len(pcm), _STREAM_CHUNK_BYTES):
            stt.stream_data(pcm[start:start + _STREAM_CHUNK_BYTES])
        # stream_stop() of OPM 2.x reads the result before the thread ends
        stt.stream_data(None)
        stt.stream.join()
        if errors:
            raise errors[0]
        return stt.stream_stop()
    finally:
        threading.excepthook = excepthook
        # stream_start() finalizes a stream that is still here, and fails again
        stt.stream = None


class STTAPIEventHandler(AsyncEventHandler):
    """Wyoming event handler for STT.

    Accumulates audio chunks, runs transcription on AudioStop, and sends
    back a single ``Transcript`` event (matching the wyoming-faster-whisper
    reference; OVOS STT plugins are non-streaming, so no partial
    ``TranscriptChunk`` envelope is emitted).

    The blocking plugin call runs in a thread. All connections share the
    plugin and its lock: OVOS STT plugins keep state in the instance, and Vosk
    aborts the process when two threads use one recognizer.
    """

    def __init__(
            self,
            wyoming_info: Info,
            stt: STT,
            stt_lock: asyncio.Lock,
            *args,
            **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.stt = stt
        self.stt_lock = stt_lock
        self.wyoming_info_event = wyoming_info.event()
        self.audio = bytes()
        self.audio_converter = AudioChunkConverter(
            rate=16000,
            width=2,
            channels=1,
        )
        self._language: str | None = None

    # ------------------------------------------------------------------
    # Audio chunk handling
    # ------------------------------------------------------------------

    def handle_audio_chunk(self, event: Event) -> None:
        chunk = AudioChunk.from_event(event)
        chunk = self.audio_converter.convert(chunk)
        self.audio += chunk.audio

    # ------------------------------------------------------------------
    # Core transcription (runs in executor to avoid blocking the loop)
    # ------------------------------------------------------------------

    async def handle_stt(self, audio: bytes) -> str:
        if not audio:
            return ""
        audio_data = AudioData(
            audio,
            sample_rate=self.audio_converter.rate,
            sample_width=self.audio_converter.width,
        )
        async with self.stt_lock:
            return await asyncio.to_thread(_transcribe, self.stt, audio_data, self._language)

    async def handle_audio_end(self, text: str) -> None:
        await self.write_event(
            Transcript(text=text, language=self._language).event()
        )
        _LOGGER.debug("Completed request: %r", text[:80])
        self.audio = bytes()
        self._language = None

    # ------------------------------------------------------------------
    # Wyoming event dispatch
    # ------------------------------------------------------------------

    async def handle_event(self, event: Event) -> bool:
        try:
            if AudioChunk.is_type(event.type):
                if not self.audio:
                    _LOGGER.debug("Receiving audio")
                self.handle_audio_chunk(event)
                return True

            if AudioStop.is_type(event.type):
                text = await self.handle_stt(self.audio)
                _LOGGER.info(text)
                await self.handle_audio_end(text)
                return False  # single-use handler per faster-whisper pattern

            if Transcribe.is_type(event.type):
                transcribe = Transcribe.from_event(event)
                # "auto" is a request for no particular language, not a language
                self._language = None if transcribe.language == "auto" else transcribe.language
                _LOGGER.debug("Transcribe event (lang=%s)", self._language)
                return True

            if Describe.is_type(event.type):
                await self.write_event(self.wyoming_info_event)
                _LOGGER.debug("Sent info")
                return True

            _LOGGER.debug("Unexpected event: type=%s", event.type)
            return True

        except Exception as err:
            _LOGGER.exception("STT handler error")
            await self.write_event(
                Error(text=str(err), code=err.__class__.__name__).event()
            )
            return False
