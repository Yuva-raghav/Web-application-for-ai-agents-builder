from pydantic import BaseModel, Field
from typing import List, Dict, Any

class Node(BaseModel):
    id: str
    type: str # 'input', 'agent', 'tool', 'output'
    data: Dict[str, Any] = Field(default_factory=dict)
    
class Edge(BaseModel):
    source: str
    target: str

class Workflow(BaseModel):
    nodes: List[Node]
    edges: List[Edge]

class ExecutionRequest(BaseModel):
    workflow: Workflow
    user_input: str
