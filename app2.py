from fastapi import FastAPI, HTTPException, Request
import random
import time
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

app = FastAPI()

# Prometheus metrics
REQUEST_COUNT = Counter("api_requests_total", "Total API requests", ["endpoint"])
REQUEST_EXCEPTIONS = Counter("api_request_exceptions_total", "Total exceptions thrown", ["endpoint"])
REQUEST_LATENCY = Histogram("api_request_latency_seconds", "API request latency", ["endpoint"])

@app.middleware("http")
async def prometheus_middleware(request: Request, call_next):
    endpoint = request.url.path
    REQUEST_COUNT.labels(endpoint=endpoint).inc()
    start_time = time.time()
    
    try:
        response = await call_next(request)
    except Exception:
        REQUEST_EXCEPTIONS.labels(endpoint=endpoint).inc()
        raise

    latency = time.time() - start_time
    REQUEST_LATENCY.labels(endpoint=endpoint).observe(latency)
    return response


@app.get("/simulate")
def simulate_error():
    """
    Simulate random API behavior: normal, slow, or error.
    """
    choice = random.choice(["normal", "latency", "error", "overload"])

    if choice == "latency":
        time.sleep(random.uniform(1, 3))  # artificial latency
        return {"status": "slow response"}

    elif choice == "error":
        raise HTTPException(status_code=500, detail="Simulated server error")

    elif choice == "overload":
        raise HTTPException(status_code=503, detail="Server overloaded")

    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
