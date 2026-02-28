import networkx as nx
import json
import pickle
import os
from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv
import numpy as np
import uuid

load_dotenv()


GRAPH_FILE = "tool_graph.pkl"
SIMILARITY_THRESHOLD = 0.865

embeddings = OpenAIEmbeddings(
    base_url=os.getenv("OPENAI_BASE_URL"),
    api_key=os.getenv("OPENAI_API_KEY")
)


def _load_graph() -> nx.Graph:
    if os.path.exists(GRAPH_FILE):
        with open(GRAPH_FILE, "rb") as f:
            return pickle.load(f)
    return nx.DiGraph()

def _save_graph(G: nx.DiGraph):
    with open(GRAPH_FILE, "wb") as f:
        pickle.dump(G, f)

async def memory_retrieve(prompt: str) -> str | None:
    G = _load_graph()
    
    if len(G.nodes) == 0:
        return None

    query_embedding = await embeddings.aembed_query(prompt)
    query_vec = np.array(query_embedding)

    best_match = None
    best_score = 0

    for node, data in G.nodes(data=True):
        if "embedding" not in data:
            continue
        node_vec = np.array(data["embedding"])
        score = np.dot(query_vec, node_vec) / (np.linalg.norm(query_vec) * np.linalg.norm(node_vec))
        print(f"Node: {node}, similarity: {score:.3f}")
        if score > best_score:
            best_score = score
            best_match = node

    if best_score >= SIMILARITY_THRESHOLD:
        matched_data = G.nodes[best_match]
        print(f"Matched filename: {matched_data.get('filename', 'NOT FOUND')}")
        print(f"Cache hit: {best_match} (score: {best_score:.3f})")
        return best_match
    
    print(f"No cache hit, best score was: {best_score:.3f}")
    return None

async def memory_store( data: dict):
    G = _load_graph()
    embedding = await embeddings.aembed_query(data["prompt"])
    query_vec = np.array(embedding)
    key = f"tool:{uuid.uuid4().hex[:8]}"

    # loop BEFORE adding the new node
    edges_to_add = []
    for node, node_data in G.nodes(data=True):
        if "embedding" not in node_data:
            continue
        node_vec = np.array(node_data["embedding"])
        score = np.dot(query_vec, node_vec) / (np.linalg.norm(query_vec) * np.linalg.norm(node_vec))
        if score >= 0.80:
            edges_to_add.append((key, node, score))

    # now add the node
    G.add_node(key, **data, embedding=embedding)

    # then add edges
    for src, dst, weight in edges_to_add:
        G.add_edge(src, dst, weight=weight)

    _save_graph(G)
    print(f"Stored in graph: {key}, edges added: {len(edges_to_add)}")