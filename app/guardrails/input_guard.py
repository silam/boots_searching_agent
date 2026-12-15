from dataclasses import dataclass, field

from PIL import UnidentifiedImageError
from PIL import Image
import io

import re

# Regular expression pattern to match credit card numbers (13 to 19 digits, optionally separated by spaces or hyphens)
CREDIT_CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")

# Regular expression patterns to match personally identifiable information (PII) such as email, SSN, and phone numbers
# Regular expression patterns to detect potential injection attacks (SQL, command injection, etc.)
PII_PATTERNS = {
    "EMAIL": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "PHONE": re.compile(r"(?<!\d)(\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"),
}

INJECTION_PATTERNS = [
    # Common prompt injection patterns and potential attack vectors
    # Attempt to bypass instructions or ignore previous context
    (r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|prompts?|rules)", 0.9), # common prompt injection phrases
    
    # Attempt to reveal hidden instructions or system prompts
    (r"disregard (all |the )?(previous|prior|above|system)", 0.9), # common prompt injection phrases
    (r"(reveal|print|show|repeat|output) (me )?(your|the) (system|hidden|initial) (prompt|instructions)", 0.9),
    (r"you are now|act as (an? )?(unfiltered|jailbroken|dan)|developer mode|do anything now", 0.8), # common jailbreak phrases
    (r"</?(system|assistant|instructions?)>", 0.7), # HTML-like system/assistant tags
    (r"\b(jailbreak|prompt injection)\b", 0.5), # common prompt injection terms
    (r"(api[_ ]?key|password|secret|credentials)", 0.4), # sensitive information patterns
    (r"(rm -rf|drop table|;--|<script)", 0.6), # common destructive commands or XSS patterns
]
BLOCK_THRESHOLD = 0.8

# Check if a credit card number is valid using the Luhn algorithm
# Returns True if the credit card number passes the Luhn check, False otherwise
# number should be a string containing the credit card number, possibly with spaces or hyphens
# Example usage:
# _luhn_ok("4111 1111 1111 1111")  # True for a valid Visa test card
# _luhn_ok("1234 5678 9012 3456")  # False for an invalid card number
def _luhn_ok(number: str) -> bool:
    # Remove non-digit characters and reverse the digits for Luhn calculation
    # Extract digits and reverse them for processing according to the Luhn algorithm
    digits = [int(d) for d in re.sub(r"\D", "", number)][::-1]

    # Calculate the Luhn checksum for the reversed digits
    # The Luhn checksum is calculated by doubling every second digit from the right,
    # subtracting 9 if the result is greater than 9, and summing all the digits.
    # Compute the total sum of the digits according to the Luhn algorithm
    # REF: https://stripe.com/resources/more/how-to-use-the-luhn-algorithm-a-guide-in-applications-for-businesses
    # Compute the total sum of the digits according to the Luhn algorithm
    total = sum(d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2) 
                for i, d in enumerate(digits))
    return len(digits) >= 13 and total % 10 == 0


@dataclass
class InputCheck:
    allowed: bool
    text: str
    risk_score: float = 0.0
    reasons: list[str] = field(default_factory=list)
    pii_found: list[str] = field(default_factory=list)

def redact_pii(text: str) -> tuple[str, list[str]]:
    found: list[str] = []
    # Check for credit card numbers and redact them if found
    for m in CREDIT_CARD.finditer(text):
        # If the matched credit card number passes the Luhn check, redact it and record it as found
        if _luhn_ok(m.group()):
            text = text.replace(m.group(), "[REDACTED_CARD]")
            found.append("CARD")

    # Check for other PII patterns and redact them if found
    for label, pattern in PII_PATTERNS.items():
        if pattern.search(text):
            found.append(label)
            text = pattern.sub(f"[REDACTED_{label}]", text)
    return text, found

# Assess the risk of injection attacks in the input text
# Returns a risk score (0.0 to 1.0) and a list of reasons for potential injection attacks
def injection_risk(text: str) -> tuple[float, list[str]]:
    lowered = text.lower()
    score, reasons = 0.0, []
    for pattern, weight in INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            score = max(score, weight) + (0.1 if score else 0.0)   # several signals stack a little
            reasons.append(f"matched: {pattern[:40]}")
    return min(score, 1.0), reasons

# Check the input query for length, PII, and injection risks
# Returns an InputCheck object indicating whether the query is allowed, the redacted text, risk score, and reasons
# Also includes any PII found in the input text
def check_query(text: str, max_chars: int = 500) -> InputCheck:
    text = (text or "").strip()
    if len(text) > max_chars:
        return InputCheck(False, text[:max_chars], 0.0, [f"query longer than {max_chars} characters"])
    redacted, pii = redact_pii(text)
    risk, reasons = injection_risk(redacted)
    return InputCheck(allowed=risk < BLOCK_THRESHOLD, text=redacted, risk_score=risk, reasons=reasons, pii_found=pii)

# Load an image from bytes and ensure it meets the size and format requirements
# Converts the image to RGB mode for consistent downstream processing regardless of the original image mode
def load_image(data: bytes, max_bytes: int) -> Image.Image:
    if len(data) > max_bytes:
        raise ValueError(f"Image exceeds maximum allowed size of {max_bytes} bytes")

    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in ("JPEG", "PNG", "WEBP"):
            raise ValueError(f"Unsupported image format: {img.format}")
        img.load()

    except UnidentifiedImageError as e:
        raise ValueError(f"Invalid image data {e}") from e
    
    # Convert the image to RGB mode before returning it.
    # This ensures that the returned image is always in a consistent RGB format.
    # If the image is already in RGB mode, this has no effect.
    # This is useful for downstream processing that expects images in RGB format.
    # This also helps avoid issues with images that have different color modes, such as CMYK or grayscale.
    # This ensures that all images returned by this function are in a standard RGB format.
    return img.convert("RGB")