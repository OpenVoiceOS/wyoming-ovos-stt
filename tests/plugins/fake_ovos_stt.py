"""OPM STT plugins that report how the server called them."""

import time

from ovos_plugin_manager.templates.stt import STT, StreamingSTT, StreamThread
from ovos_plugin_manager.utils.audio import AudioData
from ovos_utils import classproperty
from ovos_utils.log import LOG


class FakeSTT(STT):
    active = 0

    def __init__(self, config=None):
        super().__init__(config)
        LOG.info("the OVOS logger writes to stdout")

    def execute(self, audio, language=None):
        if not isinstance(audio, AudioData):
            raise TypeError("not an OPM AudioData")
        if not audio.frame_data:
            raise ValueError("empty audio")
        if self.config.get("fails"):
            raise ConnectionRefusedError("the plugin failed")
        if self.config.get("returns_none"):
            return None
        self.active += 1
        time.sleep(0.2)
        concurrent = self.active
        self.active -= 1
        return f"lang={language} seconds={len(audio.frame_data) / 32000} concurrent={concurrent}"

    @classproperty
    def available_languages(cls):
        return {"pt-PT", "en-US"}


class FakeStreamThread(StreamThread):
    def handle_audio_stream(self, audio, language):
        size = sum(len(chunk) for chunk in audio)
        self.text = f"lang={language} seconds={size / 32000}"


class FakeStreamingSTT(StreamingSTT):
    def create_streaming_thread(self):
        return FakeStreamThread(self.queue, self.lang)

    @classproperty
    def available_languages(cls):
        return {"pt-PT", "en-US"}
