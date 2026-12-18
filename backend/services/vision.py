import base64
import json
import os
import re
from typing import Any, Dict

import httpx
from dotenv import load_dotenv

load_dotenv()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_VISION_MODEL = os.getenv("OLLAMA_VISION_MODEL", "llama3.2-vision")

SYSTEM_PROMPT = """You are a garment analyst for a winter travel packing assistant.
Inspect the clothing photo and respond with ONLY valid JSON (no markdown, no explanation):
{
  "item_type": "short name e.g. Fleece Hoodie, Cotton T-Shirt, Puffer Jacket, Wool Cap, Denim Jeans",
  "category": "one of: outer, mid, top, bottom, accessory",
  "fabric": "estimated primary fabric: cotton, fleece, wool, nylon, polyester, denim, or blend",
  "warmth": integer 1 to 5 (1=light/hot weather, 5=heavy winter),
  "breathability": integer 1 to 5 (1=windproof/traps heat, 5=airy/breathable),
  "best_stage": "one of: Departure (Cold), Transit (AC / Overnight), Destination (Warm), Rain / Wind Buffer",
  "note": "one crisp sentence on texture feel and why it suits that climate stage"
}"""


def _extract_json(text: str) -> Dict[str, Any]:
    cleaned = text.strip()
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        raise ValueError("No JSON object found in model output")
    return json.loads(match.group(0))


def _heuristic_from_filename(filename: str) -> Dict[str, Any]:
    low = filename.lower()
    if any(k in low for k in ["puffer", "jacket", "coat"]):
        return {
            "item_type": "Puffer Jacket",
            "category": "outer",
            "fabric": "nylon",
            "warmth": 5,
            "breathability": 2,
            "best_stage": "Departure (Cold)",
            "note": "Estimated quilted nylon shell; blocks wind during departure and folds into a pillow on overnight trains.",
            "detector": "fallback-heuristic",
        }
    if any(k in low for k in ["hoodie", "sweatshirt", "fleece"]):
        return {
            "item_type": "Fleece Hoodie",
            "category": "mid",
            "fabric": "fleece",
            "warmth": 4,
            "breathability": 2,
            "best_stage": "Transit (AC / Overnight)",
            "note": "Estimated soft brushed fleece; ideal for chilly AC coaches and easy to peel off once temperatures pass 24°C.",
            "detector": "fallback-heuristic",
        }
    if any(k in low for k in ["sweater", "wool", "knit", "cardigan"]):
        return {
            "item_type": "Knit Sweater",
            "category": "mid",
            "fabric": "wool",
            "warmth": 4,
            "breathability": 3,
            "best_stage": "Departure (Cold)",
            "note": "Estimated wool-blend knit; traps warmth well in dry winter mornings without bulk.",
            "detector": "fallback-heuristic",
        }
    if any(k in low for k in ["jean", "denim", "pant", "trouser", "jogger"]):
        return {
            "item_type": "Denim / Travel Pants",
            "category": "bottom",
            "fabric": "denim",
            "warmth": 3,
            "breathability": 3,
            "best_stage": "Transit (AC / Overnight)",
            "note": "Estimated mid-weight weave; sturdy enough for transit and versatile across mild destination evenings.",
            "detector": "fallback-heuristic",
        }
    if any(k in low for k in ["cap", "beanie", "scarf", "muffler", "sock"]):
        return {
            "item_type": "Winter Accessory",
            "category": "accessory",
            "fabric": "wool",
            "warmth": 4,
            "breathability": 2,
            "best_stage": "Transit (AC / Overnight)",
            "note": "Estimated warm knit accessory; keep in your carry-on to stop drafts during early morning arrivals.",
            "detector": "fallback-heuristic",
        }
    return {
        "item_type": "Cotton T-Shirt",
        "category": "top",
        "fabric": "cotton",
        "warmth": 1,
        "breathability": 5,
        "best_stage": "Destination (Warm)",
        "note": "Estimated breathable cotton knit; best base layer under a hoodie and solo wear in warm destination afternoons.",
        "detector": "fallback-heuristic",
    }


async def analyze_garment_with_ollama(filename: str, content: bytes) -> Dict[str, Any]:
    """Send image to local Ollama vision model; falls back gracefully if Ollama isn't running."""
    b64_img = base64.b64encode(content).decode("utf-8")
    payload = {
        "model": OLLAMA_VISION_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Analyze this clothing photo (filename: {filename}) and return only the JSON object.",
                "images": [b64_img],
            },
        ],
        "stream": False,
        "options": {"temperature": 0.1},
    }
    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(f"{OLLAMA_HOST}/api/chat", json=payload)
            resp.raise_for_status()
            raw_text = resp.json().get("message", {}).get("content", "")
            parsed = _extract_json(raw_text)
            return {
                "item_type": str(parsed.get("item_type", "Garment")),
                "category": str(parsed.get("category", "top")).lower(),
                "fabric": str(parsed.get("fabric", "blend")).lower(),
                "warmth": max(1, min(5, int(parsed.get("warmth", 3)))),
                "breathability": max(1, min(5, int(parsed.get("breathability", 3)))),
                "best_stage": str(parsed.get("best_stage", "Transit (AC / Overnight)")),
                "note": str(parsed.get("note", "Estimated from photo. Tap fabric to adjust if needed.")),
                "detector": f"ollama:{OLLAMA_VISION_MODEL}",
            }
    except Exception:
        return _heuristic_from_filename(filename)
