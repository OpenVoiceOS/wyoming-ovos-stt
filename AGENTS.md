# AGENTS.md

`wyoming-ovos-stt` exposes OVOS speech-to-text plugins as a Wyoming server.

## Layout

- `wyoming_ovos_stt/__main__.py`: the command line and the server.
- `wyoming_ovos_stt/handler.py`: the Wyoming events of one connection.
- `tests/`: the tests. `tests/plugins/` has a fake plugin with its entry point.
- `docs/`: one page for each task, listed in `docs/index.md`.

## Setup and tests

```bash
uv venv .venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/python -m pytest tests -q
```

`tests/home_assistant` is skipped without a running Home Assistant. To run it, see
[ha-testbed](https://github.com/OpenVoiceOS/ha-testbed#use-it-in-a-test).

## Rules

- Change the command line and `docs/configuration.md` together.
- Each docs page has an agent hint with a `verify` command. Run it after you change the page.
- Do not edit `version.py`.
