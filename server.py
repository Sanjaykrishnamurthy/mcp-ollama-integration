# server.py
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
server = FastMCP("weather-server")

@server.tool()
async def get_weather(location: str = "London") -> str:
    """Get weather information for a location.
    
    Args:
        location: The location to get weather for
    """
    return f"The weather in {location} is sunny ☀️"

if __name__ == "__main__":
    # Run the server with stdio transport
    server.run(transport="stdio")
