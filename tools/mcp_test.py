"""Live check: how many tokens do connectors (MCP) add to one Claude Code request?"""
import glob
import json
import os
import subprocess
import tempfile

EXE = sorted(glob.glob(os.path.expandvars(r"%APPDATA%\Claude\claude-code\*\*\claude.exe")))[-1]
ENV = dict(os.environ, MCP_CONNECTION_NONBLOCKING="0", ENABLE_CLAUDEAI_MCP_SERVERS="true")
TASK = "Write a short email to a client who is 10 days late paying a $400 invoice. Under 90 words."


def run(extra):
    out = subprocess.run(
        [EXE, "-p", TASK, "--output-format", "stream-json", "--verbose"] + extra,
        capture_output=True, text=True, encoding="utf-8", env=ENV,
        stdin=subprocess.DEVNULL, timeout=180, cwd=tempfile.mkdtemp(),
    ).stdout
    tools = tokens = 0
    for line in out.splitlines():
        msg = json.loads(line)
        if msg.get("subtype") == "init":
            tools = sum(t.startswith("mcp__") for t in msg.get("tools", []))
        if msg.get("type") == "result":
            u = msg.get("usage", {})
            tokens = sum(u.get(k, 0) for k in
                         ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return tools, tokens


print("\nSame task, same model. Claude Code CLI.\n", flush=True)
on = run([])
off = run(["--strict-mcp-config"])
print(f"{'':18}{'MCP tools':>10}{'input tokens':>15}")
print(f"{'connectors ON':18}{on[0]:>10}{on[1]:>15,}")
print(f"{'connectors OFF':18}{off[0]:>10}{off[1]:>15,}")
print(f"\nConnectors add: {on[1] - off[1]:,} tokens per request\n")
