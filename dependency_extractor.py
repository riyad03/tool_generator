from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os
import ast

load_dotenv()

llm = ChatOpenAI(
    model=os.getenv("_MODEL_NAME", "claude-sonnet-4-5-20250929"),
    base_url=os.getenv("OPENAI_BASE_URL"),
    api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0
)

def extract_dependencies(tool_code: str) -> list[str]:
    """Asks the LLM to extract pip-installable dependencies from the tool code."""
    response = llm.invoke([
        {"role": "system", "content": """You are a Python dependency extractor.
Given Python code, return ONLY a valid Python list of pip package names needed to run it.
Do not include standard library modules (os, sys, re, json, etc.).
Output ONLY the list literal. Nothing else. No markdown.
Example: ["requests", "beautifulsoup4"]
If no dependencies needed, output: []"""},
        {"role": "user", "content": tool_code}
    ])
    
    try:
        return ast.literal_eval(response.content.strip())
    except Exception:
        return []