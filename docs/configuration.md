# Configuration
<!-- agent-hint
covers: the command line flags and the plugin settings
source: wyoming_ovos_stt/__main__.py
generated: no
verify: diff <(grep -o 'add_argument("--[a-z-]*\|^ *"--[a-z-]*",' wyoming_ovos_stt/__main__.py | grep -o -- '--[a-z-]*' | sort) <(grep -o '^| `--[a-z-]*' docs/configuration.md | grep -o -- '--[a-z-]*' | sort)
see: home_assistant.md
-->

CLI flags configure the bridge itself. `mycroft.conf` (the standard OVOS config
stack) configures the **STT plugin**, and the bridge reads it at startup.

## CLI

| Argument | Required | Default | Meaning |
| --- | --- | --- | --- |
| `--plugin-name` | Yes | none | OVOS STT plugin module name (e.g. `ovos-stt-plugin-server`) |
| `--uri` | Yes | none | `tcp://HOST:PORT` or `unix:///path` |
| `--debug` | No | `False` | DEBUG-level logging |
| `--log-format` | No | `%(levelname)s:%(name)s:%(message)s` | Python log format |
| `--version` | No | none | print the version and exit |

`--uri` is required (unlike the TTS and wake-word bridges, which default to
`stdio://`) because the STT bridge is meant for a persistent TCP/Unix endpoint.

## Plugin configuration

Plugin settings are read from `mycroft.conf` under `stt.<plugin-name>`. The
section key must match the value passed to `--plugin-name`:

```json
{
  "lang": "en-US",
  "stt": {
    "ovos-stt-plugin-server": {
      "url": "https://stt.openvoiceos.pt/stt"
    },
    "ovos-stt-plugin-fasterwhisper": {
      "model": "base"
    }
  }
}
```

## Language

The language of a request is the `language` field of the Wyoming `Transcribe` event. When the
client sends none, or `auto`, the plugin uses its own setting: `stt.<plugin-name>.lang`, or else
the top-level `lang`.

The `Info` response lists the languages of the plugin. The `Transcript` has the language of the
request, and no language when the client sends none.

## Supported plugins

Any plugin that implements `STT` from `ovos_plugin_manager.templates.stt`. For
example:

| Plugin | Plugin |
| :--- | :--- |
| `ovos-stt-plugin-fasterwhisper` | `ovos-stt-plugin-server` |
| `ovos-stt-plugin-whisper` | `ovos-stt-plugin-vosk` |
| `ovos-stt-plugin-whispercpp` | `ovos-stt-plugin-chromium` |
| `ovos-stt-plugin-pocketsphinx` | `ovos-stt-plugin-azure` |

Install the plugin in the same environment as the server. It is not a dependency of the server.

---
[Home](index.md) · [Home Assistant →](home_assistant.md)
