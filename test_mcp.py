import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    async with streamablehttp_client(
        "http://127.0.0.1:8001/mcp",
        headers={"Authorization": "Bearer general_key"},
    ) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool("list_sources", {})
            print("Finance-visible sources:")
            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

if __name__ == "__main__":
    asyncio.run(main())


