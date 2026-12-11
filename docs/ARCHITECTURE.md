---
title: "Three-hop chain: skill -> MCP server -> one-shot worker -> /bin/echo"
kind: "architecture"
summary: "A skill request reaches /bin/echo through .pi/skills/echo/SKILL.md -> mcp__echo__echo in echo_mcp.py -> echo_agent.py subprocess; each hop speaks JSON and only the last touches a real binary."
tags: [mcp, stdio, skills, subprocess]
---

This repo has no application code of its own. It is a wiring example proving that a
Pi skill can drive a real MCP server, which in turn shells out to a worker process.
Nothing listens on a port — every hop is stdio.

That is a packaging choice, not a property of MCP. `docs/mcp-overview.svg` draws the
same tool call landing in two places: the stdio child process used here, and a
streamable HTTP endpoint elsewhere. The skill, the tool name, and the payload are
identical in both; only the `mcp.json` entry differs, and the demo could move to the
second arrangement without touching a line of Python.

```mermaid
flowchart TD
    A[".pi/skills/echo/SKILL.md<br/>model instruction only"] -->|"calls tool mcp__echo__echo"| B["echo_mcp.py<br/>FastMCP, transport=stdio"]
    B -->|"subprocess.run, input=JSON"| C["echo_agent.py<br/>one process per call"]
    C -->|"subprocess.run, no shell"| D["/bin/echo"]
    D -.->|"stdout"| C
    C -.->|'{"output": ...}'| B
    B -.->|"JSON-RPC result"| A
```

## Design rules

- **The skill carries behaviour, not access.** `SKILL.md` is read by the model. It
  can be ignored or overridden by other instructions, so it must never be the only
  thing standing between a request and a dangerous action.
- **`exposure: direct` is a deliberate choice.** The tool is declared to the model
  like a built-in, because there is exactly one tool. A larger server should use
  `codemode` (the default) or `deferred` so its tools do not flood the prompt.
- **Transport is configuration, not architecture.** stdio buys zero infrastructure
  and dies with the session; HTTP buys reach at the cost of a deployment, a TLS
  endpoint, and auth. Neither changes what the model sees, so pick per environment
  and do not let the choice leak into the server module.
- **The server is an adapter, not a brain.** `echo_mcp.py` holds no logic beyond
  validation and transport. Anything real belongs in the worker.
- **The worker is independently runnable.** `echo_agent.py` takes JSON on stdin and
  prints JSON on stdout, which is how it can be tested with `printf | python` and
  debugged with no model, no Pi, and no MCP in the loop.
- **stdout is sacred.** In a stdio MCP server, stdout is the protocol channel a stray
  `print()` corrupts. Diagnostics go to stderr.

## Trust boundary

`.pi/mcp.json` is a project resource and is ignored until the project is trusted
(`~/.pi/agent/trust.json`, written by `/trust` or the startup prompt). `pi mcp list`
tells you which of the two cases you are in, verbatim:

```text
echo: connected, 1 tool (direct, project)
```

versus

```text
No MCP servers configured. Add them to ~/.pi/agent/mcp.json or .pi/mcp.json.
<path>/.pi/mcp.json is ignored because the project is not trusted.
```

Non-interactive modes (`-p`, JSON, RPC) cannot show the trust prompt. Set
`defaultProjectTrust: "always"` or use an interactive session once.
