import logging
import time

from fastapi import FastAPI,Request
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO)

app = FastAPI (title="SeatDesk API")

## Allow exactly the frontend origin required by the assignment.
app.add_middleware(
    CORSMiddleware,
    allow_origins = ["http://localhost:5500"],
    allow_credentials = True,
    allow_methods = ["*"],
    allow_headers = ["*"],
)

# Measure and log every request.
@app.middleware("http")
async def process_time_middleware(request: Request, call_next):
    start_time = time.perf_counter()

    response = await call_next(request)

    elapsed_time = time.perf_counter() - start_time
    response.headers["X-Process-Time"] = str(elapsed_time)

    logging.info(
        "%s %s completed with status %s in %.6f seconds",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_time,
    )

    return response

@app.get("/health")
def health_check():
    return {"status" : "ok"}
