# Home Assistant integration
<!-- agent-hint
covers: how to add the server to Home Assistant, use it in an assistant, and what to do when it fails
source: wyoming_ovos_stt/__main__.py
generated: no
verify: grep -v '^verify:' docs/home_assistant.md | grep -q 'wyoming-ovos-stt --uri tcp://0.0.0.0:7891 --plugin-name ovos-stt-plugin-fasterwhisper' && grep -q '"--uri"' wyoming_ovos_stt/__main__.py
see: protocol.md
-->

Home Assistant talks to the server through its
[Wyoming integration](https://www.home-assistant.io/integrations/wyoming/).

## Add the service

1. Start the server on a TCP address that Home Assistant can reach, see the
   [README](../README.md#home-assistant) for the installation:

   ```bash
   wyoming-ovos-stt --uri tcp://0.0.0.0:7891 --plugin-name ovos-stt-plugin-fasterwhisper
   ```

2. In Home Assistant, open **Settings > Devices & services > Add integration > Wyoming
   Protocol**, and give the host and the port (`7891`). A Home Assistant container that uses
   the network of its host reaches a server on the same computer at `127.0.0.1`.

The server does not announce itself, so add it by host and port.

## Use it in an assistant

Open **Settings > Voice assistants** and select **Add assistant**. Set the **Conversation
agent**, for example *Home Assistant*, and the **Language**. Then set:

- **Speech-to-text**: `ovos-stt-plugin-fasterwhisper`

Press **Create**. The other parts of the pipeline are in the same dialog.

## Notes

- The server answers each connection with one transcript, then closes it.
- It converts the audio to 16 kHz, 16-bit mono.
- Run one process for each plugin and port.
- `ovos-stt-plugin-server` sends the audio to an OVOS STT server, a public one unless you set
  `url` in its settings.

## Troubleshooting

| What you see | Cause | What to do |
| :--- | :--- | :--- |
| Home Assistant cannot connect | the server does not listen on an address that Home Assistant reaches | use `tcp://0.0.0.0:7891` and check the firewall |
| the server stops with `Cannot listen on tcp://0.0.0.0:7891` | the text after the address says it: another program uses the port, or the address is not one of this computer | stop that program or use another port here and in Home Assistant, or use `0.0.0.0` as the address |
| the assistant does not understand speech any more | the server stopped | start the server again. Home Assistant connects to it at the next request |
| the server stops with `The STT plugin <name> is not installed` | the plugin is not installed for the server | run `pip install` in the environment of the server |
| the server starts slowly the first time, and Home Assistant cannot connect | the plugin downloads its model | wait for the line `Starting on`, or set a smaller `model` |

---
[← Configuration](configuration.md) · [Home](index.md) · [Wyoming protocol →](protocol.md)
