import time

from phb.safe_math import safe_calc as _safe_calc

# -------------------
# SAFE TOOL SYSTEM
# -------------------

def run_tool(tool_name, input_text):
    tool_name = tool_name.lower()

    if tool_name == "time":
        return time.ctime()

    if tool_name == "calc":
        return safe_calc(input_text)

    if tool_name == "analyze":
        return analyze_text(input_text)

    return "Tool not found"

# -------------------
# SAFE CALCULATOR (NO EVAL)
# -------------------
def safe_calc(expr):
    try:
        return _safe_calc(expr)
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError):
        return "Calc error"

# -------------------
# SIMPLE TEXT ANALYZER
# -------------------
def analyze_text(text):
    words = text.split()
    return {
        "word_count": len(words),
        "char_count": len(text),
        "avg_word_length": sum(len(w) for w in words) / len(words) if words else 0
    }
