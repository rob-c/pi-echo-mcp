# pi-echo-mcp

A minimal, end-to-end verified demo of a **Pi skill driving a real MCP server over
stdio**, which in turn shells out to a worker process. No web server, no listening
port, no network on the demo path. Every hop is JSON on stdin/stdout.

This is a reference shape, not an application. The point is the wiring: a model
instruction, an MCP server entry, a server module, and a worker that touches an
actual binary. Swap the last hop and you have something useful.

![Where the tool runs is a configuration detail: one Pi session calls mcp__echo__echo over MCP/JSON-RPC, and the same call reaches either a stdio server Pi spawns locally (echo_mcp.py to echo_agent.py to /bin/echo) or a streamable HTTP endpoint on someone else's machine with its own backend. Only the .pi/mcp.json entry differs.](docs/mcp-overview.svg)

*This repo uses the teal lane. The blue lane is the same tool reached over the
network — same skill, same tool name, same argument, same JSON result. MCP is a wire
format, so the server does not have to live on the machine doing the calling.*

## The four layers

| File | Role |
|---|---|
| `.pi/skills/echo/SKILL.md` | Model instruction only. Says to call `mcp__echo__echo` with `{"message": ...}` and forbids using bash `echo` or inventing the output. |
| `.pi/mcp.json` | Declares server `echo`: `type: stdio`, `command: ./.venv/bin/python`, `args: ["echo_mcp.py"]`, `exposure: direct`. Relative `command` is why Pi must be launched from the project root, and why the venv must exist first. |
| `echo_mcp.py` | FastMCP server. The `echo` tool runs `subprocess.run([sys.executable, ".../echo_agent.py"], input=json.dumps({"message": message}), check=True, timeout=10)` and returns `json.loads(result.stdout)`. |
| `echo_agent.py` | Reads one JSON object from stdin, runs `subprocess.run(["/bin/echo", message], check=True, timeout=5)`, prints `{"output": stdout.removesuffix("\n")}`. |

The skill is a model instruction, not a permission boundary. Pi's other tools stay
available unless separately restricted.

## The same tool, on someone else's machine

The demo runs `stdio` because it needs no infrastructure: Pi spawns the server, the
server is a child process, and it dies with the session. Nothing about the skill or
the tool call depends on that. A server reachable over the network speaks the same
protocol, and the config entry is the only edit:

```json
{
    "mcpServers": {
        "echo-http": {
            "type": "http",
            "url": "https://mcp.example.com/mcp",
            "headers": { "Authorization": "Bearer ${ECHO_TOKEN}" },
            "exposure": "direct"
        }
    }
}
```

`${ECHO_TOKEN}` is read from the environment, so no secret belongs in the file. This
entry parses and validates — pointed at an unreachable host, `pi mcp list` reports
`failed / fetch failed` rather than a configuration error. What is missing is a
server at that URL, not a different integration.

## Requirements

- Linux or macOS with `/bin/echo` and Python 3.10+ (`mcp` requires `>=3.10`).
- Pi with native MCP support. Verified on **Pi 1.8.0** with **mcp 1.30.0**; the floor
  in `requirements.txt` is `mcp>=1.9.4`, because Pi does not probe pre-1.9.4 Python
  servers for the newer stateless protocol revision.

## Setup

From this directory. Keep the hidden `.pi` directory.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Test 1 — the worker alone

```bash
printf '%s\n' '{"message":"Hello World"}' | .venv/bin/python echo_agent.py
```

Expected:

```json
{"output": "Hello World"}
```

## Test 2 — the MCP server alone

One JSON-RPC line is enough to see it answer:

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"probe","version":"0"}}}' \
  | .venv/bin/python echo_mcp.py
```

Expected, verbatim on pip-fresh `mcp` 1.30.0 (one line, wrapped here):

```json
{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","capabilities":{"experimental":{},"prompts":{"listChanged":false},"resources":{"subscribe":false,"listChanged":false},"tools":{"listChanged":false}},"serverInfo":{"name":"Echo","version":"1.30.0"}}}
```

## Test 3 — the whole chain through Pi

Pi reads project servers from `.pi/mcp.json`, but only after the project is
trusted. Trust once, from this directory:

```bash
pi          # answer yes to the trust prompt, then /quit
pi mcp list # expect: echo: connected, 1 tool (direct, project)
```

Then either start a session and type, or run one prompt and exit:

```bash
pi -p "/skill:echo Hello World"
```

Expected: the model calls `mcp__echo__echo` with `{"message":"Hello World"}`, gets
`{"output": "Hello World"}` back, and returns `Hello World` without touching bash.

Pi launches the MCP process; the MCP launches the worker on each call. No separate
startup command.

## How it breaks

- **No `.venv`** — the `command` path does not resolve, the server never starts, and
  `pi mcp list` reports it disconnected.
- **A stray `print()` in `echo_mcp.py`** — stdout is the JSON-RPC stream. Logging
  goes to stderr, always.
- **`/bin/echo` flag semantics leak through** — a message of `-n` or `-e` is read as
  a flag, so this is not a byte-exact arbitrary-string round trip. Shell
  metacharacters are passed as arguments, never executed.

## Where this goes next

The pattern is the deliverable: keep the skill thin, keep `exposure` explicit, keep
the server a protocol adapter, and keep the worker a plain process that a human can
run and test without Pi in the loop. Test 1 and Test 2 exist so the worker and server
can be debugged with no model involved, which is where most time is actually spent.

To build on it, replace `echo_agent.py` with a real one-shot worker (a CLI, an
analysis step, a search) and leave every other file alone. Only the payload shape in
`echo_mcp.py` and the parameter list in `SKILL.md` change.

See `docs/ARCHITECTURE.md` for the layer diagram and the design rules behind it.

Pi MCP documentation: <https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/mcp.md>
