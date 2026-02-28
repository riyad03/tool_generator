import subprocess
import sys
import os

def setup_global_env():
    env_dir = os.path.join("tool_envs", "global")
    if os.name == "nt":
        python_exe = os.path.join(env_dir, "Scripts", "python.exe")
    else:
        python_exe = os.path.join(env_dir, "bin", "python")

    if not os.path.exists(env_dir):
        print(f"Creating global environment at {env_dir}...")
        subprocess.run([sys.executable, "-m", "venv", env_dir], check=True)
    else:
        print(f"Global environment already exists at {env_dir}.")

    print("Installing base dependencies (numpy, requests, beautifulsoup4)...")
    subprocess.run([python_exe, "-m", "pip", "install", "numpy", "requests", "beautifulsoup4"], check=True)
    print("Setup complete.")

if __name__ == "__main__":
    setup_global_env()
