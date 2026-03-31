import os

SANDBOX_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'sandbox_files'))
# Ensure the directory exists
os.makedirs(SANDBOX_DIR, exist_ok=True)

def run_file_reader(filename: str) -> str:
    """Read a file solely from the sandbox_files directory."""
    # Ensure filename doesn't contain path traversal
    safe_filename = os.path.basename(filename)
    filepath = os.path.join(SANDBOX_DIR, safe_filename)
    
    if not os.path.exists(filepath):
        return f"Error: File '{safe_filename}' not found in sandbox_files directory."
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {e}"

TOOL_DEF = {
    "type": "function",
    "function": {
        "name": "file_reader",
        "description": "Read the contents of a local file in the sandbox directory.",
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "The name of the file to read (must be in the sandbox folder)"
                }
            },
            "required": ["filename"]
        }
    }
}
