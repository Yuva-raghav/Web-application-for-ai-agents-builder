import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load env before imports that use it
load_dotenv(override=True)

from models.schema import ExecutionRequest
from agent_engine import execute_workflow_sync
from tools import AVAILABLE_TOOLS

app = FastAPI(title="AI Agent Builder Platform API")

# Setup CORS for local vanilla JS frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/execute-workflow")
def execute_workflow(req: ExecutionRequest):
    # API key check bypassed since it's temporarily hardcoded

    try:
        result = execute_workflow_sync(req.workflow, req.user_input)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/tools/run")
def run_tool(tool_name: str, args: dict):
    if tool_name not in AVAILABLE_TOOLS:
        raise HTTPException(status_code=404, detail=f"Tool {tool_name} not found")
    try:
        res = AVAILABLE_TOOLS[tool_name](**args)
        return {"result": res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
