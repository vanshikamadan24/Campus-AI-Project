import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from backend.mcp_client.client import load_mcp_tools

load_dotenv()

llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "qwen/qwen3.6-27b"),
    temperature=0,
    api_key=os.getenv("GROQ_API_KEY"),
).bind(parallel_tool_calls=False)

print("Connecting to MCP server and loading tools...")
tools = load_mcp_tools()
print(f"Loaded {len(tools)} tool(s): {[t.name for t in tools]}")

memory = MemorySaver()
agent = create_react_agent(llm, tools, checkpointer=memory)