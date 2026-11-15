"""Pull the Python code out of a model answer."""

import re
import textwrap

# A fenced block: ```lang, then the body, then ```. A block that is never closed
# (the answer was cut off) runs to the end of the text.
_FENCE = re.compile(r"```[ \t]*([\w+-]*)[^\n]*\n(.*?)(?:```|\Z)", re.DOTALL)
_PYTHON = ("python", "py", "python3")


def extract_code(text):
    """Return (code, method). method is python_block, plain_block, or raw (no code block found)."""
    blocks = _FENCE.findall(text)
    for languages, method in ((_PYTHON, "python_block"), (("",), "plain_block")):
        bodies = [body for language, body in blocks if language.lower() in languages]
        if bodies:
            # Take the first block that defines a function: later blocks are often example usage.
            code = next((body for body in bodies if "def " in body), bodies[0])
            return textwrap.dedent(code).strip("\n"), method
    return text.strip(), "raw"
