import ast
import operator

def eval_expr(expr):
    """
    Evaluates a mathematical expression safely.
    Supports basic arithmetic operators.
    """
    operators = {
        ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.BitXor: operator.xor,
        ast.USub: operator.neg
    }

    def eval_(node):
        if isinstance(node, ast.Num):
            return node.n
        elif isinstance(node, ast.BinOp):
            return operators[type(node.op)](eval_(node.left), eval_(node.right))
        elif isinstance(node, ast.UnaryOp):
            return operators[type(node.op)](eval_(node.operand))
        else:
            raise TypeError(node)

    try:
        return str(eval_(ast.parse(expr, mode='eval').body))
    except Exception as e:
        return f"Error evaluating expression: {e}"

def run_calculator(expression: str) -> str:
    return eval_expr(expression)

TOOL_DEF = {
    "type": "function",
    "function": {
        "name": "calculator",
        "description": "Evaluate a mathematical expression. Input should be a valid basic math string like '4 * 250 + 15'",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "The mathematical expression to evaluate"
                }
            },
            "required": ["expression"]
        }
    }
}
