
from sympy import false


class InputCheck:
    allowed: bool
    text: str    

def check_query(text: str, max_chars: int = 500) -> InputCheck:
    # Implement the input validation logic here
    check = InputCheck()
    check.text = text
    check.allowed = len(text) <= max_chars

    return InputCheck(check.allowed, text[:max_chars])

    