import hashlib
import io
from typing import List, Optional, Tuple

import pyautogui
import pytesseract


def screenshot_text(region: Tuple[int, int, int, int], lang: str) -> Tuple[str, List[str]]:
    image = pyautogui.screenshot(region=region)
    image_hash = hash_image(image)
    text = pytesseract.image_to_string(image, lang=lang)
    lines = clean_lines(text)
    return image_hash, lines


def hash_image(image) -> str:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return hashlib.sha256(buffer.getvalue()).hexdigest()


def hash_text(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def clean_lines(text: str) -> List[str]:
    lines = [line.strip() for line in text.splitlines()]
    return [line for line in lines if line]


def find_trigger_line(lines: List[str], keywords: List[str]) -> Optional[str]:
    for line in reversed(lines):
        lowered = line.lower()
        for keyword in keywords:
            if keyword.lower() in lowered:
                return line
    return None
