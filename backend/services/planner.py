import math
import os
from typing import Any, Dict, List

import httpx
from dotenv import load_dotenv

load_dotenv()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_TEXT_MODEL = os.getenv("OLLAMA_TEXT_MODEL", "llama3.2")

ACTIVITY_EXTRA = {
    "casual": {"buffer_note": "One extra breathable tee + socks for spills or a surprise late evening.", "extra_tops": 0, "extra_warm": 0},
    "picnic": {"buffer_note": "One light scarf/throw + stain-backup top for grass and outdoor breeze.", "extra_tops": 1, "extra_warm": 0},
    "camping": {"buffer_note": "One dry thermal + extra wool socks reserved strictly for sleeping.", "extra_tops": 1, "extra_warm": 1},
    "wedding": {"buffer_note": "One wrinkle-free backup layer + warm shawl/stole for open-lawn nights.", "extra_tops": 1, "extra_warm": 1},
}

TRANSIT_ADVICE = {
    "train_ac": "AC coaches drop sharply between 1 AM and 5 AM. Wear a breathable base layer with one fleece/hoodie on top so you can peel it off before reaching your destination.",
    "train_sleeper": "Sleeper coaches have strong window drafts overnight. Keep a wind-blocking outer layer, cap, and socks inside your daypack—never at the bottom of your suitcase.",
    "flight": "Cabins stay cool (19–21°C) even when your destination is warm. Board in your heaviest layer to save cabin bag weight and unzip on landing.",
    "bus": "Overnight buses swing from stuffy to freezing AC. Use a zip-up mid-layer you can slip on and off from your seat.",
}


async def _optional_ollama_summary(prompt: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=18.0) as client:
            resp = await client.post(
                f"{OLLAMA_HOST}/api/generate",
                json={"model": OLLAMA_TEXT_MODEL, "prompt": prompt, "stream": False, "options": {"temperature": 0.2}},
            )
            resp.raise_for_status()
            text = (resp.json().get("response") or "").strip()
            if text:
                return text
    except Exception:
        pass
    return ""


async def build_travel_plan(
    origin_w: Dict[str, Any],
    dest_w: Dict[str, Any],
    travel_mode: str,
    days: int,
    activity: str,
    closet_items: List[Dict[str, Any]],
) -> Dict[str, Any]:
    days = max(1, min(int(days), 14))
    act_key = activity.lower() if activity.lower() in ACTIVITY_EXTRA else "casual"
    act = ACTIVITY_EXTRA[act_key]

    delta_c = round(dest_w["max_c"] - origin_w["min_c"], 1)
    origin_cold = origin_w["min_c"] <= 16
    dest_warm = dest_w["max_c"] >= 24
    dest_cold = dest_w["min_c"] <= 14

    # Count detected sets from uploaded closet
    tops = [i for i in closet_items if i.get("category") in ("top",)]
    bottoms = [i for i in closet_items if i.get("category") in ("bottom",)]
    mids = [i for i in closet_items if i.get("category") in ("mid",)]
    outers = [i for i in closet_items if i.get("category") in ("outer",)]
    accessories = [i for i in closet_items if i.get("category") in ("accessory",)]

    detected_sets = min(max(len(tops), 1 if closet_items else 0), max(len(bottoms), 1 if (tops and bottoms) else 0))

    # Smart Min / Recommended / Max sets + 1 Worst-Case Buffer
    min_tops = max(2, math.ceil(days * 0.7))
    rec_tops = days + act["extra_tops"]
    max_tops = days + 1 + act["extra_tops"]

    min_bottoms = max(1, math.ceil(days / 3))
    rec_bottoms = max(2, math.ceil(days / 2))
    max_bottoms = min(days, rec_bottoms + 1)

    rec_warm = (1 if (origin_cold or travel_mode in ("train_ac", "train_sleeper", "bus")) else 0) + (1 if dest_cold else 0) + act["extra_warm"]
    rec_warm = max(1 if origin_cold else 0, min(rec_warm, 3))

    # Weight saved vs. naive packing (packing heavy layers for every day)
    naive_kg = round(days * 1.15, 1)
    smart_kg = round(rec_tops * 0.22 + rec_bottoms * 0.45 + rec_warm * 0.6 + 0.55, 1)
    saved_kg = round(max(0.5, naive_kg - smart_kg), 1)

    # 3-stage Peel-Off Timeline
    stage_01 = {
        "number": "01",
        "title": f"Depart {origin_w['city']} · {origin_w['min_c']}°C–{origin_w['max_c']}°C",
        "wear": (
            "Breathable cotton base + warm mid-layer (fleece/knit) + wind-blocking outer if leaving early morning."
            if origin_cold
            else "Light cotton base + easy zip layer kept folded in your carry-on."
        ),
        "action": "Board dressed for departure so heavy fabric stays on your body instead of eating suitcase volume.",
    }
    stage_02 = {
        "number": "02",
        "title": f"In Transit · {travel_mode.replace('_', ' ').upper()}",
        "wear": TRANSIT_ADVICE.get(travel_mode, TRANSIT_ADVICE["train_ac"]),
        "action": "Keep your cap, socks, and one fresh base tee inside the top pocket of your daypack.",
    }
    stage_03 = {
        "number": "03",
        "title": f"Arrive {dest_w['city']} · {dest_w['min_c']}°C–{dest_w['max_c']}°C",
        "wear": (
            f"Peel off the outer and mid layers before exiting. Switch straight to breathable cotton—{dest_w['city']} peaks near {dest_w['max_c']}°C."
            if dest_warm
            else f"Keep your mid-layer on and add a warm outer for evening drops near {dest_w['min_c']}°C."
        ),
        "action": (
            "Fold the warm transit hoodie inside your daypack's dry sleeve until the return journey."
            if dest_warm
            else "Unpack your backup thermal for nights and keep your wind shell ready."
        ),
    }

    # Bag Split
    carry_on = []
    suitcase = []
    for item in closet_items:
        if item.get("category") in ("outer", "mid", "accessory"):
            carry_on.append({"label": item["item_type"], "detail": f"{item['fabric']} · warmth {item['warmth']}/5", "id": item["item_id"]})
        else:
            suitcase.append({"label": item["item_type"], "detail": f"{item['fabric']} · breathability {item['breathability']}/5", "id": item["item_id"]})

    if not carry_on:
        carry_on.append({"label": "Primary Transit Layer (Hoodie / Fleece)", "detail": "Wear at departure, peel off before arrival", "id": "rec-transit"})
        if origin_cold:
            carry_on.append({"label": "Cap & Warm Socks", "detail": "Overnight draft protection", "id": "rec-acc"})
    if not suitcase:
        suitcase.append({"label": f"{rec_tops}× Breathable Tops (Cotton)", "detail": f"For {days}-day {activity} itinerary", "id": "rec-tops"})
        suitcase.append({"label": f"{rec_bottoms}× Travel Bottoms", "detail": "Re-wear across 2 days each", "id": "rec-bottoms"})

    # Missing-gap warnings
    gaps = []
    if origin_cold and not (outers or mids):
        gaps.append(f"No warm layer uploaded yet for {origin_w['city']} ({origin_w['min_c']}°C) or overnight transit. Add at least 1 fleece or windbreaker.")
    if dest_warm and len([i for i in tops if i.get("fabric") == "cotton" or i.get("warmth", 3) <= 2]) < min_tops:
        gaps.append(f"You need at least {min_tops} breathable light tops for {dest_w['city']} ({dest_w['max_c']}°C)—upload or pack extra cotton tees.")
    if max(origin_w.get("rain_prob", 0), dest_w.get("rain_prob", 0)) >= 35:
        gaps.append("Rain chance is elevated (35%+). Add a light nylon/water-resistant shell to your carry-on.")
    if act_key == "camping" and not accessories:
        gaps.append("Camping selected without accessories—add dry sleep socks and a warm beanie.")

    # Optional Ollama natural-language pitch summary
    llm_note = await _optional_ollama_summary(
        f"In 2 crisp sentences (no bullets), give practical packing advice for a student or parent traveling "
        f"{days} days from {origin_w['city']} ({origin_w['min_c']}C-{origin_w['max_c']}C) to {dest_w['city']} "
        f"({dest_w['min_c']}C-{dest_w['max_c']}C) by {travel_mode.replace('_', ' ')} for {activity}. "
        f"Highlight peeling off warm transit layers on arrival and packing 1 worst-case buffer set."
    )

    return {
        "route": {"origin": origin_w, "destination": dest_w, "travel_mode": travel_mode, "days": days, "activity": act_key},
        "climate_shift_c": delta_c,
        "detected_inventory": {
            "total_items": len(closet_items),
            "complete_sets": detected_sets,
            "tops": len(tops),
            "bottoms": len(bottoms),
            "warm_layers": len(mids) + len(outers),
            "accessories": len(accessories),
        },
        "set_range": {
            "min": {"tops": min_tops, "bottoms": min_bottoms, "warm_layers": max(0, rec_warm - 1)},
            "recommended": {"tops": rec_tops, "bottoms": rec_bottoms, "warm_layers": rec_warm},
            "max": {"tops": max_tops, "bottoms": max_bottoms, "warm_layers": rec_warm + 1},
            "buffer_set": act["buffer_note"],
            "estimated_bag_kg": smart_kg,
            "weight_saved_kg": saved_kg,
        },
        "timeline": [stage_01, stage_02, stage_03],
        "bag_split": {"carry_on": carry_on, "suitcase": suitcase},
        "gaps": gaps,
        "return_reminder": (
            f"Before heading back to {origin_w['city']} ({origin_w['min_c']}°C), move your warm layer and socks back into your carry-on 2 hours before departure."
        ),
        "ai_summary": llm_note or (
            f"A {abs(delta_c)}°C climate shift between {origin_w['city']} and {dest_w['city']} means your warm layer belongs in your carry-on, not multiplied in your suitcase. Pack {rec_tops} light tops, {rec_bottoms} bottoms, {rec_warm} warm layer(s), and one emergency buffer set."
        ),
    }
