from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from pathlib import Path
from dotenv import load_dotenv
import yaml
import os

load_dotenv()
llm = ChatOpenAI(
    model=os.getenv("_MODEL_NAME", "claude-sonnet-4-6"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://llm.ai.syntax-rnd.com/"),
    api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0
)

def load_prompt(name: str):
    path = Path(f"prompts/{name}.yaml")
    return yaml.safe_load(path.read_text())

def run_doc_finder(prompt_text: str) -> str | None:
    prompt_data = load_prompt("doc_finder")
    system_prompt = prompt_data["system_prompt"]
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt_text}
    ]
    
    response = llm.invoke(messages)
    url = response.content.strip()
    
    return None if url.lower() == "none" else url