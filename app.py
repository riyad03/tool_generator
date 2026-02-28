from fastapi import FastAPI, Request
from toolgenerator import call_agent
from kwargs_extractor_agent import run_kwargs_extractor
from service.tool_saver import get_tool_filename, save_tool_to_file
from service.tool_executer import execute_tool
from doc_find_agent import run_doc_finder
from service.memory_service import memory_retrieve,memory_store,_load_graph
from mcpclient.mcp_client import get_mcp_client
from code_tester_agent import run_code_tester
from pathlib import Path
from datetime import date
import os
   

app = FastAPI()


# Change testloop definition to accept tool_code and tool_params
async def testloop(doc_url, image_url, doc_url_array, image_url_array, prompt_text, MAX_RETRIES, tool_code, tool_params):
    for attempt in range(MAX_RETRIES):
        print(f"Testing attempt {attempt + 1}...")
        
        # Ensure we have the latest params for testing
        test_params = tool_params.copy()
        if image_url: test_params["image_url"] = image_url
        if doc_url: test_params["doc_url"] = doc_url
        if doc_url_array: test_params["doc_url_array"] = doc_url_array
        if image_url_array: test_params["image_url_array"] = image_url_array

        evaluation = await run_code_tester(tool_code, test_kwargs=test_params)
        print(f"Evaluation: {evaluation}")

        if evaluation["valid"]:
            return tool_code 

        print(f"Failed: {evaluation['reason']} — regenerating...")
        tool_result = await call_agent(
            f"{prompt_text}\n\nPrevious attempt failed with: {evaluation['reason']}. Fix it.",
            doc_url=doc_url,
            image_url=image_url,
            doc_url_array=doc_url_array,
            image_url_array=image_url_array
        )
        tool_code = tool_result["generated_tool"]
        
        # STRIP BACKTICKS during regeneration
        if "```" in tool_code:
            tool_code = tool_code.split("```")[1]
            if tool_code.startswith("python"):
                tool_code = tool_code[6:]
            tool_code = tool_code.strip()

        tool_params = run_kwargs_extractor(prompt_text, tool_code)
        tool_params.pop("filename", None)

    return None  # failed all attempts


@app.post("/api/generate_tool")
async def receive_call(request: Request):
    payload = await request.json()
    print(f"DEBUG: Payload: {payload}")

    tool_type = payload.get("type", "generic_tool")
    prompt_text = payload.get("prompt", "")
    
    # Extract image and doc URLs
    image_url = payload.get("image_url")
    image_url_array = payload.get("image_url_array")
    if not image_url and image_url_array:
        image_url = image_url_array[0] if image_url_array else None
        
    doc_url = payload.get("doc_url")
    doc_url_array = payload.get("doc_url_array")
    if not doc_url and doc_url_array:
        doc_url = doc_url_array[0] if doc_url_array else None

    # custom_input should be all other params, including image_url and doc_url for the tool to use
    custom_input = {k: v for k, v in payload.items() if k not in ['type', 'prompt']}


    filename = get_tool_filename(tool_type, prompt_text)
    
    # Respect generate_new_tool flag
    generate_new = payload.get("generate_new_tool", False)
    if generate_new:
        print("Forced generation requested. Bypassing memory cache.")
        matched_key = None
    else:
        matched_key = await memory_retrieve(prompt_text)

    if matched_key:
        G = _load_graph()
        matched_filename = G.nodes[matched_key]["filename"]
        print(f"Matched filename: {matched_filename}")
        if custom_input:
            tool_params = custom_input
        else:
            tool_params = run_kwargs_extractor(prompt_text, Path(matched_filename).read_text())
    
        try:
            result = execute_tool(matched_filename, **tool_params)
            return {"status": "ok", "result": result}
        except Exception as e:
            return {"status": "tool_error", "message": str(e)}

    doc_source_url = run_doc_finder(prompt_text)
    print("doc url", doc_source_url)

    tool_result = await call_agent(prompt_text, doc_url=doc_source_url, image_url=image_url, doc_url_array=doc_url_array, image_url_array=image_url_array)
    tool_code = tool_result["generated_tool"]
   
    if "```" in tool_code:
        tool_code = tool_code.split("```")[1]
        if tool_code.startswith("python"):
            tool_code = tool_code[6:]
        tool_code = tool_code.strip()

    tool_params = run_kwargs_extractor(prompt_text, tool_code)
    tool_params.pop("filename", None)

    tool_code = await testloop(doc_source_url, image_url, doc_url_array, image_url_array, prompt_text, 3, tool_code, tool_params)
    if tool_code is None:
        return {"status": "error", "message": "Tool generation failed after 3 attempts"}

    save_tool_to_file(filename, tool_code)

    await memory_store( {
        "prompt": prompt_text,
        "filename": filename,
        "doc_url": doc_url or "",
        "created_at": str(date.today())
    })
    print(f"Stored in memory")

    tool_params = run_kwargs_extractor(prompt_text, tool_code)
    tool_params.update(custom_input)
    try:
        print("TOOL PARAMS:", tool_params)
        result = execute_tool(filename, **tool_params)
        return {"status": "ok", "result": result}
    except ValueError as e:
        return {"status": "tool_error", "message": str(e)}