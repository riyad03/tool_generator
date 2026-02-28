from langchain_openai import ChatOpenAI
from pathlib import Path
from dotenv import load_dotenv
import yaml
import ast
import os, re
import subprocess

_PYTHON_V=3.12

load_dotenv()

llm = ChatOpenAI(
    model=os.getenv("_MODEL_NAME", "claude-sonnet-4-5-20250929"),
    base_url=os.getenv("OPENAI_BASE_URL"),
    api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0
)

GLOBAL_ENV_PATH = os.path.join("tool_envs", "global", "Scripts", "python.exe")

def extract_dependencies(tool_code: str) -> list[str]:
    """Use LLM to extract pip-installable dependencies from tool code."""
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

def load_prompt(name: str):
    path = Path(f"prompts/{name}.yaml")
    return yaml.safe_load(path.read_text())

async def run_code_tester(tool_code: str, test_kwargs: dict = {}) -> dict:
    """
    Test a tool by running it and evaluating the result.
    
    Returns: {"valid": True/False, "reason": "explanation"}
    """
    
    if not os.path.exists(GLOBAL_ENV_PATH):
        return {
            "valid": False,
            "reason": f"Global env not found. Create with: py -{_PYTHON_V} -m venv tool_envs\\global"
        }

    # Extract and install dependencies
    deps = extract_dependencies(tool_code)
    if deps:
        print(f"Installing dependencies: {deps}")
        subprocess.run(
            [GLOBAL_ENV_PATH, "-m", "pip", "install"] + deps,
            capture_output=True,
            timeout=60
        )

    # Run the tool
    test_code = f"""
{tool_code}
try:
    result = run(**{repr(test_kwargs)})
    print("SUCCESS:", result)
except Exception as e:
    print("ERROR:", str(e))
"""

    try:
        result = subprocess.run(
            [GLOBAL_ENV_PATH, "-c", test_code],
            capture_output=True,
            text=True,
            timeout=30
        )
        output = result.stdout
        error = result.stderr
    except subprocess.TimeoutExpired:
        return {"valid": False, "reason": "Test execution timed out"}
    except Exception as e:
        return {"valid": False, "reason": f"Test failed: {str(e)}"}

    # Evaluate the result with LLM
    prompt_data = load_prompt("code_tester")
    system_prompt = prompt_data["system_prompt"]

    user_content = f"""
Tool code:
{tool_code[:2000]}

Output:
{output[:500]}

Error:
{error[:500]}

Kwargs:
{test_kwargs}
"""

    response = llm.invoke([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content}
    ])

    raw = response.content.strip()
    
    # Parse response
    
    # Remove markdown code blocks if present
    if "```" in raw:
        match = re.search(r"```(?:json|python)?\s*({.*?})\s*```", raw, re.DOTALL)
        if match:
            raw = match.group(1)
        else:
            raw = raw.split("```")[1]
            if raw.startswith("python") or raw.startswith("json"):
                raw = re.sub(r"^(?:python|json)\s*", "", raw)
            raw = raw.strip()

    # Clean up standard JSON/Python dict differences
    raw = raw.replace(": true", ": True").replace(": false", ": False")
    raw = raw.replace(": null", ": None")

    try:
        # Try ast.literal_eval first (stricter)
        evaluation = ast.literal_eval(raw)
        return evaluation if isinstance(evaluation, dict) else {"valid": False, "reason": "Invalid response"}
    except Exception:
        # Try JSON fallback
        try:
            # Revert to valid JSON for json.loads
            json_raw = raw.replace(": True", ": true").replace(": False", ": false").replace(": None", ": null")
            evaluation = json.loads(json_raw)
            return evaluation if isinstance(evaluation, dict) else {"valid": False, "reason": "Invalid response"}
        except Exception as e:
            print(f"DEBUG: Failed to parse evaluation raw content: {raw}")
            return {"valid": False, "reason": f"Failed to parse evaluation: {str(e)}"}