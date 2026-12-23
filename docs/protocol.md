# Wyoming protocol
<!-- agent-hint
covers: the Wyoming events that the server reads and sends
source: wyoming_ovos_stt/handler.py
generated: no
verify: grep -v '^verify:' docs/protocol.md | grep -q 'Transcript' && grep -q 'Transcript' wyoming_ovos_stt/handler.py
see: index.md
-->

## Event flow

```
Client → Describe
Server → Info(asr=[AsrProgram(name="ovos-stt-plugin-server", ...)])

Client → Transcribe(language="en-US")
Client → AudioStart(rate=16000, width=2, channels=1)
       → AudioChunk (PCM bytes)
       → AudioChunk ...
       → AudioStop
Server → Transcript(text="hello world", language="en-US")
```

The connection is closed after each transcription (single-use handler, like
`wyoming-faster-whisper`). Audio is converted to 16 kHz / 16-bit / mono PCM
automatically, so any input format works.

## A single Transcript

The server sends one `Transcript(text, language)` after `AudioStop`, and no partial text. The
`Info` response has `supports_transcript_streaming=False`. A streaming OVOS plugin gets the audio
in blocks after `AudioStop`, and the server sends its final text.

## Threading

`STT.execute()` is blocking, so it is run via `asyncio.to_thread()`. The event
loop stays responsive while a slow plugin transcribes.

All clients share the
plugin, and it serves one request at a time. The bridge has no timeout: a plugin
that never returns holds the requests of all clients until a restart.

## Errors

If an exception occurs while handling an event, the bridge reports it to the
client as a Wyoming `Error(text, code)` event and closes the connection.

---
[← Home Assistant](home_assistant.md) · [Home](index.md)
