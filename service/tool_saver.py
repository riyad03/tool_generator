import os
import hashlib

TOOLS_DIR = "generated_tools"

def get_tool_filename(tool_type: str, prompt: str) -> str:
    """
    Create a unique filename for the tool based on its type and prompt
    """
    
    prompt_hash = hashlib.md5(prompt.encode()).hexdigest()[:8]
    filename = f"{tool_type}_{prompt_hash}.py"
    return os.path.join(TOOLS_DIR, filename)


import ast

def validate_python_code(code: str):
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False
    

def save_tool_to_file(filename: str, code: str): 
    if code.startswith("```"):
        code = "\n".join(code.split("\n")[1:-1])

    if not validate_python_code(code):
        raise ValueError("Generated tool contains syntax errors")
    
    print("RAW TOOL OUTPUT:\n", code)
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    with open(filename, "w", encoding="utf-8") as f:
        f.write(code)

