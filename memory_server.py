"""A memory server using MCP (Model Context Protocol).

Any MCP client can start this file and use its two tools, recall and remember.
The notes themselves are stored by memory.py, in notes.json.
"""

import memory
from mcp.server import MCPServer

# The server's name, as clients see it.
server = MCPServer("memory")


@server.tool(
    description=(
        "Everything you remember about the user, one note per line with its id. "
        "Call this before answering anything about the user."
    ),
)
def recall() -> str:
    return memory.as_text(memory.load_notes())


@server.tool(
    description=(
        "Save one short, lasting fact the user told you about themselves, like "
        "'Vegetarian'. Only what they said. Never passwords or card numbers."
    ),
)
def remember(note: str) -> str:
    return memory.remember(note)


if __name__ == "__main__":
    # Run the server. By default it talks over stdin and stdout.
    server.run()
