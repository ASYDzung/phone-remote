import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


async def main():
    params = StdioServerParameters(command=sys.executable,
                                   args=[os.path.join(HERE, "mcp_server.py")])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("handshake OK, tools:", len(tools.tools))
            result = await session.call_tool("phone_info", {})
            print("phone_info ->", result.content[0].text[:200])


asyncio.run(main())
