import os
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from services.aws_storage import (
    delete_closet_item,
    get_trip_plan,
    list_closet_items,
    save_closet_item,
    save_trip_plan,
    update_closet_fabric,
    update_trip_checks,
    upload_photo_to_s3,
)
from services.planner import build_travel_plan
from services.vision import analyze_garment_with_ollama
from services.weather import fetch_city_weather

app = FastAPI(title="Layerline — Winter Wardrobe Rotator", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_INDEX = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")
)


class QuickItemRequest(BaseModel):
    item_type: str
    category: str
    fabric: str
    warmth: int
    breathability: int
    best_stage: str = "Transit (AC / Overnight)"
    note: str = "Added via quick-pick wardrobe chip."


class FabricPatchRequest(BaseModel):
    fabric: str
    warmth: int


class PlanRequest(BaseModel):
    origin: str = "Lucknow"
    destination: str = "Bengaluru"
    travel_mode: str = "train_ac"
    days: int = 4
    activity: str = "casual"


class CheckUpdateRequest(BaseModel):
    checked_items: List[str]


@app.get("/")
async def serve_frontend():
    if os.path.exists(FRONTEND_INDEX):
        return FileResponse(FRONTEND_INDEX)
    return {"status": "ok", "message": "Layerline API running"}


@app.get("/api/health")
async def health():
    return {"status": "ok", "storage": "localstack-s3-dynamodb", "ai": "ollama"}


@app.get("/api/weather")
async def weather(city: str, days: int = 3):
    return await fetch_city_weather(city, days)


@app.get("/api/closet")
async def get_closet():
    try:
        return {"items": list_closet_items()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"DynamoDB unavailable (is LocalStack running?): {exc}")


@app.post("/api/closet/quick")
async def add_quick_item(body: QuickItemRequest):
    record = save_closet_item({**body.model_dump(), "photo_url": None, "detector": "quick-chip"})
    return record


@app.post("/api/analyze")
async def analyze_uploads(files: List[UploadFile] = File(...)):
    saved = []
    for f in files:
        content = await f.read()
        if not content:
            continue
        photo_url = upload_photo_to_s3(f.filename or "garment.jpg", content, f.content_type or "image/jpeg")
        analysis = await analyze_garment_with_ollama(f.filename or "garment.jpg", content)
        record = save_closet_item({**analysis, "photo_url": photo_url, "filename": f.filename})
        saved.append(record)
    return {"uploaded": len(saved), "items": saved}


@app.patch("/api/closet/{item_id}")
async def patch_fabric(item_id: str, body: FabricPatchRequest):
    updated = update_closet_fabric(item_id, body.fabric.lower(), max(1, min(5, body.warmth)))
    return updated


@app.delete("/api/closet/{item_id}")
async def remove_item(item_id: str):
    delete_closet_item(item_id)
    return {"deleted": item_id}


@app.post("/api/plan")
async def create_plan(body: PlanRequest):
    origin_w = await fetch_city_weather(body.origin, body.days)
    dest_w = await fetch_city_weather(body.destination, body.days)
    try:
        closet = list_closet_items()
    except Exception:
        closet = []
    plan = await build_travel_plan(origin_w, dest_w, body.travel_mode, body.days, body.activity, closet)
    stored = save_trip_plan(plan)
    return stored


@app.get("/api/share/{trip_id}")
async def get_shared_plan(trip_id: str):
    plan = get_trip_plan(trip_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Trip plan not found")
    return plan


@app.patch("/api/share/{trip_id}/checks")
async def patch_checks(trip_id: str, body: CheckUpdateRequest):
    updated = update_trip_checks(trip_id, body.checked_items)
    return updated
