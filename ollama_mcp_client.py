# ollama_mcp_client.py
import asyncio
import json
from pathlib import Path
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class OllamaMCPClient:
    def __init__(self):
        # Initialize Ollama client
        self.ollama_client = OpenAI(
            base_url="http://localhost:11434/v1",
            api_key="ollama"  # Required by OpenAI client, but not used by Ollama
        )
        self.model_name = "gpt-oss:20b"
        self.mcp_tools = {}
        self.mcp_sessions = {}
        
    def load_config(self, config_path: str = "config.json") -> dict:
        """Load MCP server configuration from JSON file"""
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file {config_path} not found")
        
        with open(config_file, 'r') as f:
            return json.load(f)

    async def connect_to_mcp_servers(self):
        """Connect to all MCP servers and gather available tools"""
        print("🔌 Connecting to MCP servers...")
        
        try:
            config = self.load_config()
            
            for server_name, server_config in config["mcpServers"].items():
                server_params = StdioServerParameters(
                    command=server_config["command"],
                    args=server_config["args"],
                    env=server_config.get("env", {})
                )
                
                print(f"   Connecting to {server_name}...")
                
                # Store connection for later use
                stdio_context = stdio_client(server_params)
                read_stream, write_stream = await stdio_context.__aenter__()
                
                session_context = ClientSession(read_stream, write_stream)
                session = await session_context.__aenter__()
                
                # Initialize and get tools
                await session.initialize()
                tools = await session.list_tools()
                
                # Store session and tools
                self.mcp_sessions[server_name] = {
                    'session': session,
                    'stdio_context': stdio_context,
                    'session_context': session_context
                }
                
                for tool in tools.tools:
                    self.mcp_tools[tool.name] = {
                        'server': server_name,
                        'description': tool.description,
                        'inputSchema': tool.inputSchema
                    }
                
                print(f"   ✅ Connected to {server_name}, found tools: {[t.name for t in tools.tools]}")
                
        except Exception as e:
            print(f"❌ Error connecting to MCP servers: {e}")
            raise

    async def call_mcp_tool(self, tool_name: str, arguments: dict):
        """Call an MCP tool"""
        if tool_name not in self.mcp_tools:
            raise ValueError(f"Tool {tool_name} not found")
        
        server_name = self.mcp_tools[tool_name]['server']
        session = self.mcp_sessions[server_name]['session']
        
        result = await session.call_tool(tool_name, arguments)
        return result.content[0].text if result.content else "No response"

    def create_tool_descriptions(self):
        """Create tool descriptions for the LLM"""
        if not self.mcp_tools:
            return "No tools available."
        
        descriptions = ["Available tools:"]
        for tool_name, tool_info in self.mcp_tools.items():
            descriptions.append(f"- {tool_name}: {tool_info['description']}")
        
        descriptions.append("\nTo use a tool, respond with JSON in this format:")
        descriptions.append('{"tool": "tool_name", "arguments": {"param": "value"}}')
        
        return "\n".join(descriptions)

    async def chat_with_tools(self, user_message: str):
        """Chat with Ollama using MCP tools"""
        print(f"👤 User: {user_message}")
        
        # Create system message with tool descriptions
        system_message = f"""You are a helpful assistant with access to external tools.

{self.create_tool_descriptions()}

When a user asks for information that requires a tool, use the appropriate tool by responding with the JSON format shown above. After getting tool results, provide a natural language response to the user."""

        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_message}
        ]

        # Get initial response from Ollama
        print("🤖 Thinking...")
        response = self.ollama_client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            stream=False
        )
        
        ai_response = response.choices[0].message.content
        print(f"🤖 Ollama: {ai_response}")
        
        # Check if AI wants to use a tool
        if self.is_tool_call(ai_response):
            tool_result = await self.process_tool_call(ai_response)
            
            # Add tool result to conversation and get final response
            messages.append({"role": "assistant", "content": ai_response})
            messages.append({"role": "user", "content": f"Tool result: {tool_result}"})
            
            print("🤖 Processing tool result...")
            final_response = self.ollama_client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                stream=False
            )
            
            final_answer = final_response.choices[0].message.content
            print(f"🤖 Final Answer: {final_answer}")
            return final_answer
        
        return ai_response

    def is_tool_call(self, response: str) -> bool:
        """Check if the response contains a tool call"""
        try:
            # Simple check for JSON-like structure
            return response.strip().startswith('{') and '"tool"' in response
        except:
            return False

    async def process_tool_call(self, response: str) -> str:
        """Process a tool call from the AI"""
        try:
            # Extract JSON from response
            start = response.find('{')
            end = response.rfind('}') + 1
            json_str = response[start:end]
            
            tool_call = json.loads(json_str)
            tool_name = tool_call['tool']
            arguments = tool_call.get('arguments', {})
            
            print(f"🔧 Calling tool: {tool_name} with arguments: {arguments}")
            
            result = await self.call_mcp_tool(tool_name, arguments)
            print(f"🔧 Tool result: {result}")
            
            return result
            
        except Exception as e:
            error_msg = f"Error processing tool call: {e}"
            print(f"❌ {error_msg}")
            return error_msg

    async def cleanup(self):
        """Clean up MCP connections"""
        for server_name, session_info in self.mcp_sessions.items():
            try:
                await session_info['session_context'].__aexit__(None, None, None)
                await session_info['stdio_context'].__aexit__(None, None, None)
            except:
                pass

async def main():
    print("🚀 Starting Ollama + MCP Integration Demo\n")
    
    client = OllamaMCPClient()
    
    try:
        # Connect to MCP servers
        await client.connect_to_mcp_servers()
        print("\n✅ All MCP servers connected!\n")
        
        # Interactive chat loop
        test_questions = [
            "What's the weather like in Paris?",
            "Can you check the weather in Mumbai and Tokyo?",
            "Tell me about elephants",  # Should not use tools
        ]
        
        for question in test_questions:
            print("=" * 60)
            await client.chat_with_tools(question)
            print("\n")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await client.cleanup()
        print("🏁 Demo completed!")

if __name__ == "__main__":
    asyncio.run(main())
