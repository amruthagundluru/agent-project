"""A tiny test client for memory_server.py.

It starts the memory server, lists its tools, and calls recall once.
"""

import asyncio
import pathlib
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# The server file sits in the same folder as this file.
SERVER = pathlib.Path(__file__).parent / "memory_server.py"


async def main():
    # Start memory_server.py with the same Python that runs this file.
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            # The handshake: the client and server agree on how to talk.
            await session.initialize()

            # Print each tool's name and its description, on one line.
            tools = await session.list_tools()
            for tool in tools.tools:
                description = " ".join((tool.description or "").split())
                print(f"{tool.name}: {description}")

            # Call recall with no inputs and print the text it returns.
            result = await session.call_tool("recall", {})
            print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
