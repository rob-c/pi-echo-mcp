import json
import sys
import subprocess
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Echo")

@mcp.tool()
def echo(message: str) -> dict:
    """Echo a message through the dedicated Echo Agent."""

    result = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("echo_agent.py"))],
        input=json.dumps({"message": message}),
        capture_output=True,
        text=True,
        check=True,
        timeout=10
    )

    return json.loads(result.stdout)

if __name__ == "__main__":
    mcp.run(transport="stdio")
