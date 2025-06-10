from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorClient
import threading
import time
import json
import os
from mcp_server import load_config, MCPServer
import logging
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3001"],  # Only allow React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp_api")

mcp_server: MCPServer = None

# Thread-safe lock for accessing latest results and buffered JSON content
data_lock = threading.Lock()

latest_summary = {}
buffered_json_data = {
    "metrics": None,
    "prioritized_anomalies": None,
    "gemini_analysis": None
}

# MongoDB connection - replace with your actual connection string
MONGO_URI = os.getenv("MONGO_URI") or "mongodb+srv://shanthanug00:mcpmcp@cluster0.79zutsw.mongodb.net/"
client = AsyncIOMotorClient(MONGO_URI)
db = client.get_database("mcp")  # change to your DB name
anomalies_collection = db.get_collection("anomalies")  # your collection name


def load_latest_json(log_dir, prefix):
    pattern = os.path.join(log_dir, f"{prefix}.json")
    files = [f for f in os.listdir(log_dir) if f.startswith(prefix) and f.endswith(".json")]
    if not files:
        return None
    files = sorted(files, key=lambda f: os.path.getmtime(os.path.join(log_dir, f)), reverse=True)
    latest_file = os.path.join(log_dir, files[0])
    try:
        with open(latest_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load JSON file {latest_file}: {e}")
        return None

def mcp_background_runner():
    global latest_summary, buffered_json_data
    from alert_system import alert  # import here to avoid circular imports

    while True:
        try:
            logger.info("Starting MCP monitoring cycle...")
            summary = mcp_server.run_cycle()
            if summary:
                log_dir = mcp_server.log_dir if mcp_server else "mcp_logs"

                metrics = load_latest_json(log_dir, "metrics")
                prioritized = load_latest_json(log_dir, "prioritized_anomalies")
                gemini_analysis = summary.get("gemini_analysis")

                with data_lock:
                    latest_summary = summary
                    buffered_json_data["metrics"] = metrics
                    buffered_json_data["prioritized_anomalies"] = prioritized
                    buffered_json_data["gemini_analysis"] = gemini_analysis

                logger.info("Updated in-memory buffers with latest JSON data.")

                # ✅ Trigger Slack alert with top prioritized anomalies
                

            else:
                logger.warning("run_cycle returned no summary.")

        except Exception as e:
            logger.error(f"Exception in MCP background runner: {e}", exc_info=True)

        time.sleep(mcp_server.config.collection_interval)


@app.on_event("startup")
def startup_event():
    global mcp_server
    logger.info("Starting MCPServer and background runner thread...")
    config = load_config()
    mcp_server = MCPServer(config)

    thread = threading.Thread(target=mcp_background_runner, daemon=True)
    thread.start()
    logger.info("Background monitoring thread started.")

@app.get("/results")
def get_latest_results():
    with data_lock:
        summary_copy = latest_summary.copy() if latest_summary else {}
        details_copy = {
            "metrics": buffered_json_data["metrics"],
            "prioritized_anomalies": buffered_json_data["prioritized_anomalies"]
        }
    return JSONResponse(content={
        "summary": summary_copy,
        "details": details_copy
    })

@app.get("/logs")
def get_mcp_logs():
    log_file_path = "mcp_server.log"
    if not os.path.exists(log_file_path):
        raise HTTPException(status_code=404, detail="Log file not found")

    try:
        with open(log_file_path, 'r') as f:
            logs = f.read()
        max_length = 10000
        if len(logs) > max_length:
            logs = logs[-max_length:]
        return {"logs": logs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read logs: {e}")

@app.get("/metrics")
def get_metrics():
    with data_lock:
        metrics = buffered_json_data["metrics"]
    return JSONResponse(content=metrics or {})


# NEW: Fetch anomalies directly from MongoDB instead of buffered JSON
@app.get("/anomalies")
async def get_anomalies(limit: int = 50):
    anomalies = []
    cursor = anomalies_collection.find().sort("timestamp", -1).limit(limit)
    async for doc in cursor:
        doc["_id"] = str(doc["_id"])  # convert ObjectId to str for JSON serialization
        anomalies.append(doc)
    if not anomalies:
        raise HTTPException(status_code=404, detail="No anomalies found")
    return JSONResponse(content={"error_logs": anomalies})

@app.get("/prioritized")
def get_prioritized_anomalies():
    with data_lock:
        prioritized = buffered_json_data["prioritized_anomalies"]
    return JSONResponse(content=prioritized or [])
@app.get("/gemini_analysis")
def get_gemini_analysis():
    with data_lock:
        analysis = buffered_json_data.get("gemini_analysis")
    if not analysis:
        raise HTTPException(status_code=404, detail="No Gemini analysis available")
    return JSONResponse(content=analysis)

@app.get("/query_metric")
def query_metric(query: str = Query(...), time_range: str = Query("1h")):
    try:
        result = mcp_server.query_metric(query=query, time_range=time_range)
    except Exception as e:
        logger.error(f"Error in query_metric: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])

    return JSONResponse(content=result)
