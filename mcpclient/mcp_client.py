from langchain_mcp_adapters.client import MultiServerMCPClient
import sys

def get_mcp_client() -> MultiServerMCPClient:
    return MultiServerMCPClient({
        "fetch": {
            "command": sys.executable,
            "args": ["-m", "uv", "tool", "run", "mcp-server-fetch"],
            "transport": "stdio"
        }
    })