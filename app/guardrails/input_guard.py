from dataclasses import dataclass

from PIL import UnidentifiedImageError
from PIL.Image import Image
import io


@dataclass
class InputCheck:
    allowed: bool
    text: str


def check_query(text: str, max_chars: int = 500) -> InputCheck:
    return InputCheck(allowed=len(text) <= max_chars, text=text[:max_chars])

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