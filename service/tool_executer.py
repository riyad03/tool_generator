import sys
from pathlib import Path
import os
import importlib.util
sys.path.append(str(Path(__file__).parent.parent))
from dependency_extractor import extract_dependencies
import json
import subprocess


GLOBAL_ENV_PATH = os.path.join("tool_envs", "global", "Scripts", "python.exe")

def execute_tool(toolname: str, **kwargs):
    if not os.path.exists(GLOBAL_ENV_PATH):
        raise Exception(f"Global environment not found at {GLOBAL_ENV_PATH}")
   

    tool_code = Path(toolname).read_text()
    deps = extract_dependencies(tool_code)
    
    if deps:
        print(f"Installing dependencies: {deps}")
        install_result = subprocess.run(
            [GLOBAL_ENV_PATH, "-m", "pip", "install"] + deps,
            capture_output=True,
            text=True
        )
        if install_result.returncode != 0:
            print(f"Warning: pip install had issues:\n{install_result.stderr}")


    runner_code = f"""
import json, sys
sys.path.insert(0, '')
import importlib.util
spec = importlib.util.spec_from_file_location("tool_module", r"{toolname}")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
kwargs = {kwargs}
result = module.run(**kwargs)

# ADD THIS: if result is a string, it's a code script — execute it
if isinstance(result, str):
    stripped = result.strip()
    if stripped.startswith(("import ", "from ", "def ", "class ", "#")):
        local_vars = {{}}
        exec(compile(result, "<generated_script>", "exec"), local_vars)
        result = {{k: str(v) for k, v in local_vars.items() 
                  if not k.startswith('_') and isinstance(v, (int, float, str, bool))}}
    else:
        # it's just a plain string result, wrap it
        result = {{"result": result}}

try:
    print(json.dumps(result))
except Exception:
    print(json.dumps(str(result)))
"""

    result = subprocess.run(
        [GLOBAL_ENV_PATH, "-c", runner_code],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise Exception(f"Tool execution failed:\n{result.stderr}")

    return json.loads(result.stdout.strip())