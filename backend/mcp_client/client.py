import os
import asyncio
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8001/mcp")


async def load_mcp_tools_async() -> list:
    """
    Async loader for MCP tools.
    """
    client = MultiServerMCPClient(
        {
            "campusai": {
                "transport": "http",
                "url": MCP_SERVER_URL,
            }
        }
    )

    return await client.get_tools()


def load_mcp_tools() -> list:
    """
    Sync wrapper used only during application startup.
    """
    try:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            raise RuntimeError(
                "load_mcp_tools() cannot be called inside a running event loop. "
                "Use await load_mcp_tools_async() instead."
            )

        return asyncio.run(load_mcp_tools_async())

    except Exception as e:
        raise RuntimeError(
            f"Could not connect to MCP server at {MCP_SERVER_URL}\n"
            f"Make sure backend.mcp_server.server is running.\n\n"
            f"Original Error:\n{e}"
        )