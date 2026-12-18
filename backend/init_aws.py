import os
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()

ENDPOINT_URL = os.getenv("AWS_ENDPOINT_URL", "http://localhost:4566")
REGION = os.getenv("AWS_DEFAULT_REGION", "ap-south-1")
BUCKET = os.getenv("S3_BUCKET_NAME", "layerline-closet-photos")
CLOSET_TABLE = os.getenv("DDB_CLOSET_TABLE", "LayerlineCloset")
TRIPS_TABLE = os.getenv("DDB_TRIPS_TABLE", "LayerlineTrips")

kwargs = dict(
    endpoint_url=ENDPOINT_URL,
    region_name=REGION,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "test"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "test"),
)


def init_s3():
    s3 = boto3.client("s3", **kwargs)
    try:
        s3.head_bucket(Bucket=BUCKET)
        print(f"[S3] Bucket '{BUCKET}' already exists.")
    except ClientError:
        if REGION == "us-east-1":
            s3.create_bucket(Bucket=BUCKET)
        else:
            s3.create_bucket(
                Bucket=BUCKET,
                CreateBucketConfiguration={"LocationConstraint": REGION},
            )
        print(f"[S3] Created bucket '{BUCKET}'.")


def init_table(ddb, name: str, pk: str):
    existing = ddb.list_tables().get("TableNames", [])
    if name in existing:
        print(f"[DynamoDB] Table '{name}' already exists.")
        return
    ddb.create_table(
        TableName=name,
        KeySchema=[{"AttributeName": pk, "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": pk, "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    print(f"[DynamoDB] Created table '{name}' (PK: {pk}).")


if __name__ == "__main__":
    init_s3()
    ddb = boto3.client("dynamodb", **kwargs)
    init_table(ddb, CLOSET_TABLE, "item_id")
    init_table(ddb, TRIPS_TABLE, "trip_id")
    print("LocalStack AWS resources ready.")
