from dataclasses import dataclass


@dataclass
class InputCheck:
    allowed: bool
    text: str


def check_query(text: str, max_chars: int = 500) -> InputCheck:
    return InputCheck(allowed=len(text) <= max_chars, text=text[:max_chars])
