from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from e2b_code_interpreter import Sandbox
from pathlib import Path
from dotenv import load_dotenv
import yaml
import ast
import os
import sys

load_dotenv()

llm = ChatOpenAI(
    model=os.getenv("_MODEL_NAME", "claude-sonnet-4-5-20250929"),
    base_url=os.getenv("OPENAI_BASE_URL"),
    api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0
)

class TesterState(TypedDict):
    tool_code: str
    test_kwargs: dict
    execution_output: str
    execution_error: str
    evaluation: dict

def load_prompt(name: str):
    path = Path(f"prompts/{name}.yaml")
    return yaml.safe_load(path.read_text())

import re

def extract_imports(code: str) -> list[str]:
    """Extract top-level imported module names from code."""
    matches = re.findall(r'^\s*(?:import|from)\s+([a-zA-Z0-9_]+)', code, re.MULTILINE)
    # Map stdlib + known package name differences
    pkg_map = {"cv2": "opencv-python", "PIL": "Pillow", "sklearn": "scikit-learn"}
    stdlib = sys.stdlib_module_names  # Python 3.10+
    return list({pkg_map.get(m, m) for m in matches if m not in stdlib})

def run_in_sandbox(state: TesterState) -> TesterState:
    tool_code = state["tool_code"]
    test_kwargs = state["test_kwargs"]
    output = ""
    error = ""

    sandbox = None
    try:
        sandbox = Sandbox.create()
        
        deps = extract_imports(tool_code)
        sandbox.run_code(f"""
import subprocess, sys
subprocess.run(
    [sys.executable, "-m", "pip", "install"] + {deps},
    capture_output=True
)
""")
        test_code = f"""
{tool_code}

try:
    result = run(**{repr(test_kwargs)})
    print("SUCCESS:", result)
except Exception as e:
    print("ERROR:", str(e))
"""
        result = sandbox.run_code(test_code)
        output = "\n".join(result.logs.stdout) if result.logs.stdout else ""
        error = "\n".join(result.logs.stderr) if result.logs.stderr else ""

    except Exception as e:
        error = f"Sandbox failed: {str(e)}"
    finally:
        if sandbox:
            sandbox.kill()

    return {**state, "execution_output": output, "execution_error": error}

def evaluate_execution(state: TesterState) -> TesterState:
    prompt_data = load_prompt("code_tester")
    system_prompt = prompt_data["system_prompt"]

    user_content = f"""
Tool code:
{state["tool_code"]}

Execution output:
{state["execution_output"]}

Execution error:
{state["execution_error"]}

Test kwargs used:
{state["test_kwargs"]}
"""

    response = llm.invoke([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content}
    ])

    raw = response.content.strip()
    
    # Strip markdown fences if present
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("python"):
            raw = raw[6:]
        raw = raw.strip()

    # Fix JSON booleans just in case
    raw = raw.replace(": true", ": True").replace(": false", ": False")

    try:
        evaluation = ast.literal_eval(raw)
    except Exception:
        evaluation = {"valid": False, "reason": f"Evaluator could not parse response: {raw[:100]}"}

    return {**state, "evaluation": evaluation}

def generate_test_kwargs(state: TesterState) -> TesterState:
    response = llm.invoke([
        {"role": "system", "content": """Given a Python run(**kwargs) function, 
generate realistic test input values as a Python dict literal.
Output ONLY the dict. Nothing else."""},
        {"role": "user", "content": state["tool_code"]}
    ])
    try:
        test_kwargs = ast.literal_eval(response.content.strip())
    except Exception:
        test_kwargs = {}
    return {**state, "test_kwargs": test_kwargs}

# Build graph
graph = StateGraph(TesterState)
graph.add_node("run_in_sandbox", run_in_sandbox)
graph.add_node("evaluate_execution", evaluate_execution)
graph.add_node("generate_test_kwargs",generate_test_kwargs)
graph.add_edge(START, "generate_test_kwargs")
graph.add_edge("generate_test_kwargs", "run_in_sandbox")
graph.add_edge("run_in_sandbox", "evaluate_execution")
graph.add_edge("evaluate_execution", END)
tester_app = graph.compile()

async def run_code_tester(tool_code: str, test_kwargs: dict = {}) -> dict:
    result = await tester_app.ainvoke({
        "tool_code": tool_code,
        "test_kwargs": test_kwargs,
        "execution_output": "",
        "execution_error": "",
        "evaluation": {}
    })
    return result["evaluation"]