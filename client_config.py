# client_config.py
import asyncio
import json
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

def load_config(config_path: str = "config.json") -> dict:
    """Load MCP server configuration from JSON file"""
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"Config file {config_path} not found")
    
    with open(config_file, 'r') as f:
        return json.load(f)

async def connect_to_server(server_name: str, server_config: dict):
    """Connect to a specific MCP server"""
    server_params = StdioServerParameters(
        command=server_config["command"],
        args=server_config["args"],
        env=server_config.get("env", {})
    )
    
    print(f"🔌 Connecting to {server_name}...")
    print(f"   Description: {server_config.get('description', 'No description')}")
    
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as client:
            # Initialize the client
            await client.initialize()
            print(f"✅ Connected to {server_name} successfully!")
            
            # List available tools
            tools = await client.list_tools()
            print(f"📋 Available tools in {server_name}: {[tool.name for tool in tools.tools]}")
            
            # Show tool descriptions
            for tool in tools.tools:
                print(f"   - {tool.name}: {tool.description}")

            # Call the tool with different locations
            locations = ["Bangalore", "Tokyo", "London"]
            
            for location in locations:
                print(f"\n🌤️ Getting weather for {location}...")
                result = await client.call_tool("get_weather", {"location": location})
                print(f"   Response: {result.content[0].text}")
            
            print(f"✨ Finished testing {server_name}\n")

async def main():
    print("🚀 Starting MCP Client with Configuration File\n")
    
    try:
        # Load configuration
        config = load_config()
        print(f"📄 Loaded configuration with {len(config['mcpServers'])} server(s)")
        
        # Connect to each configured server
        for server_name, server_config in config["mcpServers"].items():
            try:
                await connect_to_server(server_name, server_config)
            except Exception as e:
                print(f"❌ Failed to connect to {server_name}: {e}")
                
    except FileNotFoundError as e:
        print(f"❌ Configuration error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
