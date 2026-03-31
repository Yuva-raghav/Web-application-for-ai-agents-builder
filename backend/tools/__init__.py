from .calculator import run_calculator, TOOL_DEF as CALC_DEF
from .file_reader import run_file_reader, TOOL_DEF as FILE_DEF
from .web_search import run_web_search, TOOL_DEF as SEARCH_DEF

AVAILABLE_TOOLS = {
    "calculator": run_calculator,
    "file_reader": run_file_reader,
    "web_search": run_web_search
}

TOOL_DEFINITIONS = [
    CALC_DEF,
    FILE_DEF,
    SEARCH_DEF
]
