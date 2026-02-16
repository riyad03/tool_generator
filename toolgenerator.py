from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.messages import BaseMessage, HumanMessage
from dotenv import load_dotenv
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import WebBaseLoader
from langchain_community.vectorstores import FAISS
import os
import yaml

load_dotenv()

llm=ChatOpenAI(model="gpt-4o-mini",temperature=0)
loader=WebBaseLoader("https://www.anthropic.com/engineering/writing-tools-for-agents")
docs = loader.load()

class AgentState(TypedDict):
    messages: List[BaseMessage]
    generated_tool: str 

def load_prompt(name:str):
    path=Path(f"prompts/{name}.yaml")
    data=yaml.safe_load(path.read_text())
    return data

def generated_tool(state: AgentState) -> AgentState:
    prompt_data= load_prompt("tool_generator")

    system_prompt=prompt_data["system_prompt"]
    

    message=[{"role":"system","content":system_prompt}]+ state["messages"]

    response=llm.invoke(message)

    return {
        "messages": state["messages"]+[response],
        "generated_tool":response.content
    }



splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    model_name="gpt-4o-mini",
    chunk_size=500,
    chunk_overlap=50
)
docs=splitter.split_documents(docs)

embeddings= OpenAIEmbeddings()

vectorstore= FAISS.from_documents(docs,embeddings)

retriever = vectorstore.as_retriever()

def retriever_docs(state:AgentState)-> AgentState:
    query=state["messages"][-1].content
    docs=retriever.get_relevant_documents(query)
    context="\n\n".join(d.page_content for d in docs)
    
    return {**state, "context":context}


graph=StateGraph(AgentState)

graph.add_node("generated_tool",generated_tool)

graph.add_edge(START, "generated_tool")
graph.add_edge("generated_tool",END)

app=graph.compile()

initial_state={
    "messages":[
        HumanMessage(content="Create a tool would call chatgpt API")
    ],
    "generate_tool":""
}

result=app.invoke(initial_state)

print(result["generated_tool"])