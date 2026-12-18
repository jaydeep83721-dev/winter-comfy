import os
import time
import uuid
from typing import Any, Dict, List, Optional

import boto3
from dotenv import load_dotenv

load_dotenv()

ENDPOINT_URL = os.getenv("AWS_ENDPOINT_URL", "http://localhost:4566")
REGION = os.getenv("AWS_DEFAULT_REGION", "ap-south-1")
BUCKET = os.getenv("S3_BUCKET_NAME", "layerline-closet-photos")
CLOSET_TABLE = os.getenv("DDB_CLOSET_TABLE", "LayerlineCloset")
TRIPS_TABLE = os.getenv("DDB_TRIPS_TABLE", "LayerlineTrips")

_BOTO_KW = dict(
    endpoint_url=ENDPOINT_URL,
    region_name=REGION,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "test"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "test"),
)


def _s3():
    return boto3.client("s3", **_BOTO_KW)


def _ddb():
    return boto3.resource("dynamodb", **_BOTO_KW)


def upload_photo_to_s3(filename: str, content: bytes, content_type: str = "image/jpeg") -> str:
    ext = os.path.splitext(filename)[1] or ".jpg"
    key = f"closet/{uuid.uuid4().hex}{ext}"
    _s3().put_object(
        Bucket=BUCKET,
        Key=key,
        Body=content,
        ContentType=content_type,
    )
    return f"{ENDPOINT_URL}/{BUCKET}/{key}"


def save_closet_item(item: Dict[str, Any]) -> Dict[str, Any]:
    record = {
        "item_id": item.get("item_id") or str(uuid.uuid4())[:8],
        "created_at": int(time.time()),
        **item,
    }
    _ddb().Table(CLOSET_TABLE).put_item(Item=record)
    return record


def list_closet_items() -> List[Dict[str, Any]]:
    resp = _ddb().Table(CLOSET_TABLE).scan()
    items = resp.get("Items", [])
    items.sort(key=lambda x: x.get("created_at", 0), reverse=True)
    return items


def update_closet_fabric(item_id: str, fabric: str, warmth: int) -> Optional[Dict[str, Any]]:
    table = _ddb().Table(CLOSET_TABLE)
    resp = table.update_item(
        Key={"item_id": item_id},
        UpdateExpression="SET fabric = :f, warmth = :w, user_verified = :v",
        ExpressionAttributeValues={":f": fabric, ":w": warmth, ":v": True},
        ReturnValues="ALL_NEW",
    )
    return resp.get("Attributes")


def delete_closet_item(item_id: str) -> None:
    _ddb().Table(CLOSET_TABLE).delete_item(Key={"item_id": item_id})


def save_trip_plan(plan: Dict[str, Any]) -> Dict[str, Any]:
    trip_id = plan.get("trip_id") or str(uuid.uuid4())[:8]
    record = {
        "trip_id": trip_id,
        "created_at": int(time.time()),
        "checked_items": plan.get("checked_items", []),
        **plan,
    }
    _ddb().Table(TRIPS_TABLE).put_item(Item=record)
    return record


def get_trip_plan(trip_id: str) -> Optional[Dict[str, Any]]:
    resp = _ddb().Table(TRIPS_TABLE).get_item(Key={"trip_id": trip_id})
    return resp.get("Item")


def update_trip_checks(trip_id: str, checked_items: List[str]) -> Optional[Dict[str, Any]]:
    resp = _ddb().Table(TRIPS_TABLE).update_item(
        Key={"trip_id": trip_id},
        UpdateExpression="SET checked_items = :c",
        ExpressionAttributeValues={":c": checked_items},
        ReturnValues="ALL_NEW",
    )
    return resp.get("Attributes")
