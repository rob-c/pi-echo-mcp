import json
import sys
import subprocess

# Receive JSON request from stdin
request = json.load(sys.stdin)

# Execute the echo command
result = subprocess.run(
    ["/bin/echo", request["message"]],
    capture_output=True,
    text=True,
    check=True,
    timeout=5
)

# Return JSON response through stdout
print(json.dumps({
    "output": result.stdout.removesuffix("\n")
}))
