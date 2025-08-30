# simple_ollama_mcp.py
import asyncio
import json
from pathlib import Path
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def simple_ollama_mcp_demo():
    """Simple demo showing Ollama + MCP integration"""
    
    # Setup Ollama client
    ollama_client = OpenAI(
        base_url="http://localhost:11434/v1",
        api_key="ollama"
    )
    
    # Setup MCP client
    print("🔌 Connecting to MCP weather server...")
    config = {"mcpServers": {"weather-server": {"command": "python", "args": ["server.py"], "env": {}}}}
    
    server_params = StdioServerParameters(
        command="python",
        args=["server.py"]
    )
    
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as mcp_session:
            await mcp_session.initialize()
            print("✅ Connected to MCP weather server!")
            
            # Test questions
            questions = [
                "What's the weather in Paris?",
                "How about the weather in Tokyo?",
                "Tell me a joke about weather"
            ]
            
            for question in questions:
                print(f"\n{'='*60}")
                print(f"👤 User: {question}")
                
                # Check if question is about weather
                if "weather" in question.lower():
                    # Extract location from question using Ollama
                    location_prompt = f"""Extract the city/location name from this question about weather: "{question}"
                    
Respond with ONLY the city name, nothing else. If no city is mentioned, respond with "London"."""
                    
                    location_response = ollama_client.chat.completions.create(
                        model="gpt-oss:20b",
                        messages=[{"role": "user", "content": location_prompt}],
                        stream=False
                    )
                    
                    location = location_response.choices[0].message.content.strip()
                    print(f"🎯 Detected location: {location}")
                    
                    # Get weather from MCP
                    print("🌤️ Getting weather data from MCP server...")
                    weather_result = await mcp_session.call_tool("get_weather", {"location": location})
                    weather_data = weather_result.content[0].text
                    print(f"🔧 MCP Result: {weather_data}")
                    
                    # Ask Ollama to format the response nicely
                    format_prompt = f"""A user asked: "{question}"
                    
I got this weather data from a weather service: "{weather_data}"

Please provide a natural, helpful response to the user using this weather information."""
                    
                    formatted_response = ollama_client.chat.completions.create(
                        model="gpt-oss:20b",
                        messages=[{"role": "user", "content": format_prompt}],
                        stream=False
                    )
                    
                    print(f"🤖 Ollama Response: {formatted_response.choices[0].message.content}")
                    
                else:
                    # Regular chat without tools
                    print("💬 Regular chat (no tools needed)...")
                    response = ollama_client.chat.completions.create(
                        model="gpt-oss:20b",
                        messages=[
                            {"role": "system", "content": "You are a helpful assistant."},
                            {"role": "user", "content": question}
                        ],
                        stream=False
                    )
                    
                    print(f"🤖 Ollama Response: {response.choices[0].message.content}")

if __name__ == "__main__":
    print("🚀 Simple Ollama + MCP Integration Demo\n")
    asyncio.run(simple_ollama_mcp_demo())
    print("\n🏁 Demo completed!")
