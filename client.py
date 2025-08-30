# client.py
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    # Configure server parameters
    server_params = StdioServerParameters(
        command="python",
        args=["server.py"]
    )
    
    # Start the client, connect to the server process
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as client:
            # Initialize the client
            await client.initialize()
            
            # List available tools
            tools = await client.list_tools()
            print("Available tools:", [tool.name for tool in tools.tools])

            # Call the tool
            result = await client.call_tool("get_weather", {"location": "Bangalore"})
            print("Server response:", result.content[0].text)

if __name__ == "__main__":
    asyncio.run(main())
