import subprocess
import sys
import os

def create_env(env_name: str) -> str:
    """Creates a virtual environment and returns its python executable path."""
    env_path = os.path.join("tool_envs", env_name)
    
    if not os.path.exists(env_path):
        subprocess.run([sys.executable, "-m", "venv", env_path], check=True)
        print(f"Environment created: {env_path}")




    
    # Return path to python executable inside the venv
    if os.name == "nt":  # Windows
        return os.path.join(env_path, "Scripts", "python.exe")
    return os.path.join(env_path, "bin", "python")

def install_dependencies(python_path: str, dependencies: list[str]):
    """Installs dependencies into the virtual environment."""
    if dependencies:
        subprocess.run(
            [python_path, "-m", "pip", "install"] + dependencies,
            check=True
        )
        print(f"Installed: {dependencies}")