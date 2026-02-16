# file: agent_b_listener.py
from fastapi import FastAPI, Request

app = FastAPI()

@app.post("/api/generate_tool")
async def receive_call(request: Request):
    payload = await request.json()  # get the JSON payload from Agent A
    print("Received API call payload:", payload)
    
    # Just acknowledge the request (status 200)
    return {"status": "received"}