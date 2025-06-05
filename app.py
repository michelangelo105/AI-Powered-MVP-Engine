from fastapi import FastAPI, Request, Response, HTTPException
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import random
import time

app = FastAPI()

HTTP_REQUESTS = Counter('http_requests_total', 'HTTP Requests total', ['status_code', 'method'])
HTTP_ERRORS = Counter('api_errors_total', 'API Errors', ['error_type'])
DB_FAILURES = Counter('db_query_failures_total', 'Database Query Failures')
AUTH_FAILURES = Counter('auth_failures_total', 'Authentication Failures', ['reason'])
RATE_LIMITED = Counter('rate_limited_requests_total', 'Rate Limited Requests')
REQUEST_DURATION = Histogram('http_request_duration_seconds', 'Request latency', ['method'])

@app.middleware("http")
async def add_metrics(request: Request, call_next):
    start_time = time.time()


    # Simulate rate limiting
    if random.random() < 0.05:  # 5% chance
        RATE_LIMITED.inc()
        HTTP_ERRORS.labels(error_type="rate_limit").inc()
        HTTP_REQUESTS.labels(status_code="429", method=request.method).inc()
        return Response(content="Too Many Requests", status_code=429)

    # Call actual endpoint
    response = await call_next(request)

    # Simulate DB failure on some endpoints
    if random.random() < 0.02:
        DB_FAILURES.inc()
        HTTP_ERRORS.labels(error_type="db_failure").inc()
        response = Response(content="Database Error", status_code=500)

    # Increment request count
    HTTP_REQUESTS.labels(status_code=str(response.status_code), method=request.method).inc()

    # Observe request duration
    duration = time.time() - start_time
    REQUEST_DURATION.labels(method=request.method).observe(duration)

    return response

@app.get("/")
async def root():
    # Random delay simulating timeout
    if random.random() < 0.1:
        time.sleep(3)  # Delay > typical timeout threshold
        HTTP_ERRORS.labels(error_type="timeout").inc()
        return Response(content="Timeout Occurred", status_code=504)

    return {"message": "Hello World"}

@app.get("/metrics")
async def metrics():
    data = generate_latest()
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)
