---
name: echo
description: Echo a message using the dedicated Echo Agent.
---

# Echo

When asked to echo a message:

1. Extract the message from the user's request.
2. Call the MCP tool `mcp__echo__echo`.
3. Pass the message using the `message` parameter.
4. Return the output from the tool.

Do not execute echo directly using bash.
Do not generate the output yourself.
