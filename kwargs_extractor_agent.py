from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage
from pathlib import Path
from dotenv import load_dotenv
import yaml
import ast

load_dotenv()
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

class KwargsState(TypedDict):
    messages: List[BaseMessage]
    extracted_kwargs: dict

def load_prompt(name: str):
    path = Path(f"prompts/{name}.yaml")
    data = yaml.safe_load(path.read_text())
    return data

def extract_kwargs(state: KwargsState) -> KwargsState:
    prompt_data = load_prompt("kwargs_extractor")
    system_prompt = prompt_data["system_prompt"]
    messages = [{"role": "system", "content": system_prompt}] + state["messages"]
    response = llm.invoke(messages)
    try:
        kwargs = ast.literal_eval(response.content.strip())
    except Exception:
        kwargs = {}
    return {**state, "extracted_kwargs": kwargs}

graph = StateGraph(KwargsState)
graph.add_node("extract_kwargs", extract_kwargs)
graph.add_edge(START, "extract_kwargs")
graph.add_edge("extract_kwargs", END)
kwargs_app = graph.compile()

def run_kwargs_extractor(prompt: str, tool_code: str) -> dict:
    # Ask LLM to extract kwargs AND provide sensible test values
    # Changed name to 'kwargs_extractor' to match prompts/kwargs_extractor.yaml
    response = llm.invoke([
        {"role": "system", "content": load_prompt('kwargs_extractor')["system_prompt"]},
        {"role": "user", "content": f"Prompt: {prompt}\n\nTool code:\n{tool_code}"}
    ])
    
    try:
        return ast.literal_eval(response.content.strip())
    except Exception:
        return {}
