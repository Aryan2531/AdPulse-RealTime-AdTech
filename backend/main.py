
import os
import uuid

import redis
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="AdPulse API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this for production
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect to the same Redis instance used by your pipeline.
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
db = redis.Redis.from_url(REDIS_URL, decode_responses=True)


class CampaignInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    daily_budget: float = Field(gt=0)
    bid_cap: float = Field(gt=0)
    target_city: str
    target_segment: str = "all"


@app.get("/")
def home():
    return {"message": "AdPulse API is running"}


@app.get("/health")
def health():
    try:
        db.ping()
        return {"api": "ok", "redis": "connected"}
    except redis.RedisError:
        raise HTTPException(status_code=503, detail="Redis unavailable")


@app.post("/api/campaigns")
def create_campaign(campaign: CampaignInput):
    campaign_id = "CMP-" + uuid.uuid4().hex[:8].upper()

    campaign_data = {
        "campaign_id": campaign_id,
        "name": campaign.name,
        "daily_budget": str(campaign.daily_budget),
        "bid_cap": str(campaign.bid_cap),
        "target_city": campaign.target_city,
        "target_segment": campaign.target_segment,
        "status": "active",
    }

    try:
        # Save campaign details and register its ID.
        db.hset(f"campaign:{campaign_id}", mapping=campaign_data)
        db.sadd("adpulse:campaigns", campaign_id)
    except redis.RedisError:
        raise HTTPException(status_code=503, detail="Could not save campaign")

    return {"message": "Campaign created", "campaign": campaign_data}


@app.get("/api/campaigns")
def get_campaigns():
    try:
        campaign_ids = sorted(db.smembers("adpulse:campaigns"))
        campaigns = []

        for campaign_id in campaign_ids:
            item = db.hgetall(f"campaign:{campaign_id}")
            if item:
                campaigns.append(item)

        return campaigns
    except redis.RedisError:
        raise HTTPException(status_code=503, detail="Could not read campaigns")


@app.get("/api/metrics")
def get_metrics():
    try:
        campaign_ids = sorted(db.smembers("adpulse:campaigns"))
        result = []

        for campaign_id in campaign_ids:
            campaign = db.hgetall(f"campaign:{campaign_id}")
            metrics = db.hgetall(f"metrics:campaign:{campaign_id}")

            result.append({
                "campaign_id": campaign_id,
                "name": campaign.get("name", campaign_id),
                "daily_budget": float(campaign.get("daily_budget", 0)),
                "status": campaign.get("status", "unknown"),
                "spend": float(metrics.get("spend", 0)),
                "impressions": int(metrics.get("impressions", 0)),
                "clicks": int(metrics.get("clicks", 0)),
                "installs": int(metrics.get("installs", 0)),
                "ctr": float(metrics.get("ctr", 0)),
            })

        return result
    except redis.RedisError:
        raise HTTPException(status_code=503, detail="Could not read metrics")


@app.get("/api/ops")
def get_ops():
    try:
        return db.hgetall("metrics:ops")
    except redis.RedisError:
        raise HTTPException(status_code=503, detail="Could not read operations metrics")


@app.get("/api/cities")
def get_city_metrics():
    try:
        return db.hgetall("metrics:city")
    except redis.RedisError:
        raise HTTPException(status_code=503, detail="Could not read city metrics")
