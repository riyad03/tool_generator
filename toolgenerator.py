from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.messages import BaseMessage, HumanMessage
from dotenv import load_dotenv
from pathlib import Path
from mcpclient.mcp_client import get_mcp_client
import yaml
from langsmith import traceable
import os
import asyncio

load_dotenv()
llm = ChatOpenAI(
    model=os.getenv("_MODEL_NAME", "claude-sonnet-4-6"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://llm.ai.syntax-rnd.com/"),
    api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0,
    max_tokens=4096
)

class AgentState(TypedDict):
    messages: List[BaseMessage]
    generated_tool: str
    context: str
    doc_url: str
    image_url: str
    doc_url_array: List[str]
    image_url_array: List[str]


def load_prompt(name: str):
    path = Path(f"prompts/{name}.yaml")
    data = yaml.safe_load(path.read_text())
    return data

@traceable(name="tool_generator")
async def generated_tool(state: AgentState) -> AgentState:
    prompt_data = load_prompt("tool_generator")
    system_prompt = prompt_data["system_prompt"]
    
    context = state.get("context", "")
    full_prompt = f"{system_prompt}\n\nReference documentation to use:\n{context}"
    
    messages = [{"role": "system", "content": full_prompt}] + state["messages"]
    response = llm.invoke(messages)

    return {
        "messages": state["messages"] + [response],
        "generated_tool": response.content,
        "context": context
    }


async def retriever_docs(state: AgentState) -> AgentState:
    doc_url = state["doc_url"]
    print(f"Doc URL found: {doc_url}")
    context = ""
    target_url = doc_url if doc_url else "https://beautiful-soup-4.readthedocs.io/en/latest/"

    async def _fetch():
        client = get_mcp_client()
        tools = await client.get_tools()
        fetch_tool = next((t for t in tools if "fetch" in t.name.lower()), None)
        if fetch_tool:
            result = await fetch_tool.ainvoke({"url": target_url})
            return result if isinstance(result, str) else str(result)
        return ""

    try:
        context = (await asyncio.wait_for(_fetch(), timeout=15))[:4000]
    except asyncio.TimeoutError:
        print(f"MCP fetch timed out")
    except Exception as e:
        print(f"MCP fetch failed: {type(e).__name__}: {e}")

    return {**state, "context": context}


graph = StateGraph(AgentState)
graph.add_node("retriever_docs", retriever_docs)
graph.add_node("generated_tool", generated_tool)

graph.add_edge(START, "retriever_docs")
graph.add_edge("retriever_docs", "generated_tool")
graph.add_edge("generated_tool", END)

app = graph.compile()

async def call_agent(msg: str, doc_url: str, image_url: str = None, doc_url_array: List[str] = None, image_url_array: List[str] = None):
    # System prompt
    prompt_data = load_prompt("tool_generator")
    system_prompt = prompt_data["system_prompt"]
    
    # Prepare content for HumanMessage
    content = [{"type": "text", "text": msg}]
    
    # Add single image if provided
    if image_url:
        content.append({"type": "image_url", "image_url": {"url": image_url}})
    
    # Add image array if provided
    if image_url_array:
        for url in image_url_array:
            content.append({"type": "image_url", "image_url": {"url": url}})
            
    human_msg = HumanMessage(content=content)

    print("This is the prompt you wanted to check: ", human_msg)
    initial_state = {
        "messages": [human_msg],
        "generated_tool": "",
        "context": "",
        "doc_url": doc_url,
        "image_url": image_url or "",
        "doc_url_array": doc_url_array or [],
        "image_url_array": image_url_array or []
    }
    result = await app.ainvoke(initial_state) 
    return result
