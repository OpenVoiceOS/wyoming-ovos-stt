# wyoming-ovos-stt documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z_0-9-]*\.md)' docs/index.md | grep -v README | tr -d '()' | sort -u)
see: ../README.md
-->

Expose any [OpenVoiceOS](https://openvoiceos.org) STT plugin as a
[Wyoming protocol](https://github.com/OHF-voice/wyoming) ASR server, for use with
Home Assistant, Rhasspy, and other Wyoming-compatible voice pipelines.

The bridge loads one OVOS `STT` plugin (selected with `--plugin-name`), converts
incoming Wyoming audio to 16 kHz / 16-bit / mono, runs the plugin's blocking
call off the event loop, and returns a single `Transcript`.

## Quickstart

```bash
python3 -m venv ~/wyoming-ovos-stt
. ~/wyoming-ovos-stt/bin/activate
pip install --pre "wyoming-ovos-stt>=0.2.1a4" "ovos-stt-plugin-fasterwhisper>=0.4.1a1"
```

```bash
wyoming-ovos-stt --uri tcp://0.0.0.0:7891 --plugin-name ovos-stt-plugin-fasterwhisper
```

Add the server in Home Assistant with its host and port. See [Home Assistant](home_assistant.md).

## Pages

- **[Configuration](configuration.md)**: selecting a plugin and its
  `mycroft.conf` settings, and how the bridge resolves the language.
- **[Home Assistant](home_assistant.md)**: adding the bridge as a Wyoming STT
  service.
- **[Wyoming protocol](protocol.md)**: the event flow and why the bridge sends
  a single `Transcript` (matching `wyoming-faster-whisper`).

## Container image

The `Dockerfile` of this repository installs the server without a plugin. Add the plugin in an
image of your own, for example:

```bash
docker build -t wyoming-ovos-stt .
printf 'FROM wyoming-ovos-stt\nRUN pip install --no-cache-dir --pre ovos-stt-plugin-fasterwhisper\n' \
  | docker build -t wyoming-ovos-stt-fasterwhisper -
docker run --rm -p 7891:7891 wyoming-ovos-stt-fasterwhisper \
  --uri tcp://0.0.0.0:7891 --plugin-name ovos-stt-plugin-fasterwhisper
```

[ovos-wyoming-docker](https://github.com/OpenVoiceOS/ovos-wyoming-docker) builds such images
with compose.
