import os
import json
from openai import OpenAI
from models.schema import Workflow, Node, Edge
from tools import AVAILABLE_TOOLS, TOOL_DEFINITIONS
from memory.session import memory_store

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", ""))

def execute_workflow_sync(workflow: Workflow, user_input: str):
    """
    Executes the workflow graph.
    Assumes standard chain: Input -> Agent -> ... -> Output
    """
    session_id = "default_session"
    memory_store.get_session(session_id)["logs"] = []
    memory_store.get_session(session_id)["messages"] = [
        {"role": "system", "content": "You are an intelligent AI agent that can reason, decide actions, and use tools effectively."}
    ]
    
    # 1. Map nodes by ID
    node_map = {n.id: n for n in workflow.nodes}
    
    # 2. Find Input Node
    input_nodes = [n for n in workflow.nodes if n.type == 'input']
    if not input_nodes:
        return {"error": "No input node found", "logs": []}
    
    current_node = input_nodes[0]
    
    # Graph traversal
    visited = set()
    step_count = 0
    MAX_STEPS = 20
    
    # Store the input
    memory_store.add_log(session_id, f"Input received: {user_input}")
    
    # Send user input into the chat history immediately
    memory_store.add_message(session_id, "user", user_input)
    
    final_result = None
    
    while current_node and step_count < MAX_STEPS:
        step_count += 1
        visited.add(current_node.id)
        
        # Determine next node(s) - ignoring side connections to tools
        main_out_edges = []
        for e in workflow.edges:
            if e.source == current_node.id:
                target_n = node_map.get(e.target)
                if target_n and target_n.type != 'tool':
                    main_out_edges.append(e)
        next_node_id = main_out_edges[0].target if main_out_edges else None
        
        if current_node.type == 'input':
            # Already handled
            pass
            
        elif current_node.type == 'agent':
            agent_label = current_node.data.get('label', 'Agent')
            memory_store.add_log(session_id, f"Agent [{agent_label}] analyzing...")
            
            # Multi-agent role chaining
            agent_role = current_node.data.get('role', '')
            temp_messages = memory_store.get_messages(session_id).copy()
            if agent_role:
                temp_messages.append({"role": "system", "content": f"Your current role in the pipeline is: {agent_role}."})
            
            # Check if this agent is connected to any tools
            connected_edges = [e for e in workflow.edges if e.source == current_node.id or e.target == current_node.id]
            accessible_tools = []
            for e in connected_edges:
                other_id = e.target if e.source == current_node.id else e.source
                other_node = node_map.get(other_id)
                if other_node and other_node.type == 'tool':
                    tool_name = other_node.data.get('tool_name')
                    if tool_name not in accessible_tools:
                        accessible_tools.append(tool_name)
                    
            # Filter TOOL_DEFINITIONS based on connected tools
            active_tools = [t for t in TOOL_DEFINITIONS if t['function']['name'] in accessible_tools]
            
            # Force the agent to rely on tools if they are available
            if active_tools:
                temp_messages.append({"role": "system", "content": "IMPORTANT: You have tools attached to you. You MUST enthusiastically use these tools to fetch real data instead of answering from your training memory! If the user asks for news, dates, or search queries, ALWAYS call the web search tool."})
                
            try:
                response = client.chat.completions.create(
                    model="gpt-4o", 
                    messages=temp_messages,
                    tools=active_tools if active_tools else None
                )
                
                message = response.choices[0].message
                if message.tool_calls:
                    memory_store.add_message(session_id, "assistant", message.content, tool_calls=[tc.model_dump() for tc in message.tool_calls])
                    memory_store.add_log(session_id, f"Agent [{agent_label}] called tools: {[tc.function.name for tc in message.tool_calls]}")
                    
                    # Execute tools natively
                    for tc in message.tool_calls:
                        fn_name = tc.function.name
                        fn_args = json.loads(tc.function.arguments)
                        
                        if fn_name in AVAILABLE_TOOLS:
                            tool_result = AVAILABLE_TOOLS[fn_name](**fn_args)
                            memory_store.add_log(session_id, f"Tool '{fn_name}' returned: {tool_result}")
                            memory_store.add_message(session_id, "tool", str(tool_result), name=fn_name, tool_call_id=tc.id)
                        else:
                            memory_store.add_log(session_id, f"Error: Tool '{fn_name}' not found.")
                            memory_store.add_message(session_id, "tool", "Error: Tool not found", name=fn_name, tool_call_id=tc.id)
                    
                    # Loop back to agent with tool results
                    continue
                    
                else:
                    # No tools called
                    agent_reply = message.content or ""
                    memory_store.add_message(session_id, "assistant", agent_reply)
                    memory_store.add_log(session_id, f"Agent [{agent_label}] responded.")
                    final_result = agent_reply
            except Exception as e:
                memory_store.add_log(session_id, f"Error calling OpenAI API: {e}")
                final_result = f"Error: {e}"
                break

        elif current_node.type == 'tool':
            # Handled synchronously inside agent logic, but if explicitly visited in flow:
            pass
            
        elif current_node.type == 'output':
            memory_store.add_log(session_id, "Output reached.")
            final_result = final_result or "No output generated."
            break

        # Move to next node.
        if next_node_id:
            next_target = node_map.get(next_node_id)
            if next_target and next_target.type == 'tool':
                # Skip tool in graph traversal, find where tool goes next
                tool_out_edges = [e for e in workflow.edges if e.source == next_target.id]
                if tool_out_edges:
                    current_node = node_map.get(tool_out_edges[0].target)
                else:
                    current_node = None
            else:
                current_node = next_target
        else:
            current_node = None

    if step_count >= MAX_STEPS:
        memory_store.add_log(session_id, "Execution halted: Max steps reached.")
        
    return {
        "result": final_result,
        "logs": memory_store.get_session(session_id)["logs"]
    }
