import requests
import json
import os

def test_generate_tool():
    url = "http://127.0.0.1:5000/api/generate_tool"

    payload = {
        "type": "unique_numpy_tool",
        "prompt": "Create a tool that calculates the variance of a list of numbers using numpy. Make it unique: " + str(os.urandom(4).hex())
    }

    
    print(f"Sending request to {url}...")
    try:
        response = requests.post(url, json=payload, timeout=120)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_generate_tool()
