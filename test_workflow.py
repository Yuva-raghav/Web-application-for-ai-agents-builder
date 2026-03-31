import urllib.request
import json
import time

URL = "http://127.0.0.1:8000/execute-workflow"

workflow = {
    "nodes": [
        {"id": "node_1", "type": "input", "data": {"label": "Input", "role": ""}},
        {"id": "node_2", "type": "agent", "data": {"label": "Planner", "role": "Planner Agent"}},
        {"id": "node_3", "type": "agent", "data": {"label": "Executor", "role": "Executor Agent"}},
        {"id": "node_4", "type": "tool", "data": {"label": "Reading Sandbox", "tool_name": "file_reader"}},
        {"id": "node_5", "type": "agent", "data": {"label": "Reviewer", "role": "Reviewer Agent"}},
        {"id": "node_6", "type": "output", "data": {"label": "Output", "role": ""}}
    ],
    "edges": [
        {"source": "node_1", "target": "node_2"},
        {"source": "node_2", "target": "node_3"},
        {"source": "node_3", "target": "node_4"},
        {"source": "node_3", "target": "node_5"},
        {"source": "node_5", "target": "node_6"}
    ]
}

data = {
    "workflow": workflow,
    "user_input": "First plan how to extract the secret code from sample.txt. Then execute it. Finally, have the reviewer multiply the extracted code by 5 and format it beautifully."
}

try:
    print("Executing workflow via API...")
    start_time = time.time()
    
    req_bytes = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(URL, data=req_bytes, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as response:
        result = json.loads(response.read().decode('utf-8'))
        
    print(f"Elapsed: {time.time() - start_time:.2f}s\n")
    print(json.dumps(result, indent=2))
except Exception as e:
    print("Error:", e)
