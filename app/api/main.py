import base64
import binascii
import contextvars
import hashlib
import io
import mimetypes
import time
import uuid
from contextlib import asynccontextmanager
from app.core.logging_config import logger
from PIL import Image, UnidentifiedImageError
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import Response
from botocore.exceptions import ClientError
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from app import __version__, cache
from app.agent.llm import LLMClient
from app.agent.prompts import PROMPT_VERSION
from app.api.schemas import ResultItem, SearchRequest, SearchResponse
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.image_storage import list_s3_images, read_image
from app.agent.graph import BootSearchAgent
from app.core.container import get_engine
from app.core.models import Filters
from app.embedding.factory import get_embedders
from app.retrieval.qdrant_store import QdrantStore
from app.retrieval.search_engine import SearchEngine
from urllib.parse import quote
from app.guardrails.input_guard import load_image
from app.api import metrics as m
from app.cache.cache import build_cache, make_key

settings = get_settings()

class AppState:
    agent: BootSearchAgent
    cache = None


state = AppState()

# Application lifespan context for initializing the agent and search engine
# This context manager sets up the necessary components for the agent, including the embedding models,
# the Qdrant store, and the search engine, and then initializes the BootSearchAgent with these components.
@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = get_engine()
    state.agent = BootSearchAgent(engine, LLMClient(settings), settings)
    state.cache = build_cache(settings.redis_url)

    yield

app = FastAPI(title="Boot Searching Agent", version=__version__, lifespan=lifespan,
              description="Agentic multimodal boot search")


# ------------------------------------------------------------------ CORS middleware
# Configures Cross-Origin Resource Sharing (CORS) to allow requests from specified origins.
# This allows the frontend to make requests to the API from different origins.
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
                   allow_methods=["*"], allow_headers=["*"])

# Context variable for storing the request ID for each incoming HTTP request.
request_id_var = contextvars.ContextVar("request_id")
# ------------------------------------------------------------------ middleware
# Observes and records HTTP request metrics, including request ID, response time, and status code.
# This middleware captures the start time of the request, generates a unique request ID if not provided,
# and records the response status and latency. It also sets the appropriate headers in the response.
@app.middleware("http")
async def observe(request: Request, call_next):
    rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
    request_id_var.set(rid)
    t0 = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
    finally:
        route = request.scope.get("route")
        path = route.path if route else "unmatched"     # route template -> low-cardinality labels
        elapsed = time.perf_counter() - t0
        m.HTTP_REQUESTS.labels(request.method, path, str(status)).inc()
        m.HTTP_LATENCY.labels(request.method, path).observe(elapsed)
    response.headers["x-request-id"] = rid
    response.headers["x-response-time-ms"] = f"{elapsed * 1000:.1f}"
    return response

@app.middleware("http")
# Logs incoming HTTP requests, including method, path, status, and duration in milliseconds.
# This middleware captures the start time of the request, waits for the response, calculates the duration,
# and logs the relevant information using the configured logger.
async def log_requests(request: Request, call_next):
    start = time.time()

    try:
        response = await call_next(request)

        duration = round((time.time() - start) * 1000, 2)

        logger.info(
            "API request: method=%s path=%s status=%s duration_ms=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration
        )

        return response

    except Exception:
        logger.exception("API request failed")
        raise

app.router.lifespan_context = lifespan

# ------------------------------------------------------------------ static files
# Serves static files such as boot images from the specified directory.
def get_catalog_image(image_path: str):
    path = f"images/{image_path}"
    if not any(path == image.path for boot in state.agent.engine.catalog.values()
               for image in boot.images):
        raise HTTPException(404, "Image not found")
    if settings.image_storage == "s3" and path not in list_s3_images(settings):
        raise HTTPException(404, "Image not found")
    try:
        data = read_image(settings, path)
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") in ("NoSuchKey", "404", "NotFound"):
            raise HTTPException(404, "Image not found") from exc
        raise
    return Response(data, media_type=mimetypes.guess_type(path)[0] or "application/octet-stream")


if settings.image_storage == "local":
    app.mount("/images", StaticFiles(directory=settings.raw_dir / "images", check_dir=False), name="images")
else:
    app.add_api_route("/images/{image_path:path}", get_catalog_image, methods=["GET"],
                      include_in_schema=False)

# ------------------------------------------------------------------ API router
# Defines the API endpoints for the application.    
# The router is used to define and group related API endpoints, which are then included in the main FastAPI app.

router = APIRouter()



# ------------------------------------------------------------------ metrics
# Exposes Prometheus metrics for monitoring and observability.
# This endpoint returns the current state of all Prometheus metrics, which can be scraped by a Prometheus server.
# This endpoint is typically used by monitoring systems to collect metrics data.
# Returns the metrics in the Prometheus exposition format.
@router.get("/metrics", tags=["ops"])
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)



# ------------------------------------------------------------------ health
@router.get("/health", tags=["ops"])
def health():
    logger.info("Health check called")
    return {"status": "ok", "version": __version__}


# ------------------------------------------------------------------ catalog
@router.get("/boots/{boot_id}", tags=["catalog"])
def get_boot(boot_id: str):
    boot = state.agent.engine.catalog.get(boot_id)
    if not boot:
        raise HTTPException(404, "Boot not found")
    return boot


@router.get("/boots/{boot_id}/gallery", tags=["catalog"])
def get_boot_gallery(boot_id: str) -> list[dict[str, str]]:
    boot = get_boot(boot_id)
    return [{"view": image.view, "url": "/" + quote(image.path, safe="/")} for image in boot.images]


# ------------------------------------------------------------------ list boots
# Lists boots in the catalog, limited by the `limit` query parameter.
@router.get("/boots", tags=["catalog"])
def list_boots(limit: int = 100):
    return list(state.agent.engine.catalog.values())[:limit]

# ------------------------------------------------------------------ readiness check
@router.get("/ready", tags=["ops"])
def ready():
    engine = state.agent.engine
    return {
        "status": "ready",
        "boots": len(engine.catalog),
        "text_chunks": engine.store.count(engine.store.text_collection),
        "images": engine.store.count(engine.store.image_collection),
        "embedders": {"text": engine.text_embedder.name, "image": engine.image_embedder.name},
        "tools": engine.available_tools(),
        "cache": state.cache.backend,
        "llm": state.agent.llm.model if state.agent.llm.available else "disabled (rule-based fallback)"
        
    }

def _image_url(boot, matched_path: str | None) -> str | None:
    if not boot.images:
        return None
    image = next((im for im in boot.images if im.path == matched_path), boot.images[0])
    return "/" + quote(image.path, safe="/")

# def _image_url(boot, matched_path: str | None) -> str | None:
#     """URL of the photo to show for a result: the one that matched the query photo(s), if any."""
#     if not boot.images:
#         return None
#     idx = next((i for i, im in enumerate(boot.images) if im.path == matched_path), 0)
#     return f"/boots/{boot.id}/images/{idx}"

# ------------------------------------------------------------------ search
@router.post("/search", response_model=SearchResponse)
def search(req: SearchRequest, request: Request):

    # Preprocess the incoming request to extract valid images.
    # Extract valid images from the request, ignoring empty strings and the placeholder "string".
    t0 = time.perf_counter()
    rid = request_id_var.get()

    # Swagger UI pre-fills string fields with the literal "string"; treat it and blanks as "no image".
    # Filter out empty or placeholder images from the request.
    # Collect all images from the request, excluding empty strings and the placeholder "string".
    # The resulting list `images` will contain only valid base64-encoded images.
    # images = [i for i in [req.image_base64, *req.images_base64] if i and i.strip() and i.strip() != "string"]

    images, image_hashes = [], []


    encoded = ([req.image_base64] if req.image_base64 else []) + list(req.images_base64)
    if len(encoded) > settings.max_query_images:
        raise HTTPException(422, f"Too many photos: send at most {settings.max_query_images}")

    
    for n, item in enumerate(encoded, start=1):
        try:
            # Decode the base64-encoded image and load it into a PIL Image object.
            # Extract the raw base64-encoded data from the item.
            raw = base64.b64decode(item.split(",")[-1], validate=True)
            # Ensure the raw data is not empty.
            images.append(load_image(raw, settings.max_image_bytes))
        except (ValueError, binascii.Error) as e:
            raise HTTPException(422, f"Bad image #{n}: {e}") from e
        
        # Compute the SHA-256 hash of the raw image data for deduplication or caching purposes.
        # Append the computed hash to the list of image hashes.
        image_hashes.append(hashlib.sha256(raw).hexdigest())

    if not req.query.strip() and not images:
        raise HTTPException(422, "Either a query or at least one image must be provided")

    if req.mode == "image" and not images:
        raise HTTPException(422, "At least one image must be provided for image mode")

    # ----------------- Cache lookup
    key = make_key({
        "query": req.query,
        "images": image_hashes,
        "mode": req.mode,
        "filters": req.filters.model_dump(exclude_none=True),
        "top_k": req.top_k,
        "variant": "A",
        "pv": PROMPT_VERSION,
        "n": len(state.agent.engine.catalog)
    })

    if req.use_cache and (cached := state.cache.get(key)):
        m.CACHE_HITS.inc()
        cached = dict(cached)
        cached.update(request_id=rid, 
                      cache_hit=True, 
                      latency_ms=round((time.perf_counter() - t0) * 1000, 2))

        return cached

    
    m.CACHE_MISSES.inc()


    
    # ---------------- run the agent
    try:
        out = state.agent.run(query=req.query, 
                              images=images, 
                              mode=req.mode, 
                              user_filters=req.filters,
                              top_k=req.top_k, 
                              variant="A")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # -- Extract usage statistics and results from the agent's output.
    usage = out.get("usage")
    results = out.get("results", [])
    rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]

    # ---------------- metrics
    for step in out.get("trace", []):
        m.NODE_LATENCY.labels(step["node"]).observe(step["ms"] / 1000)
    if out.get("blocked"):
        m.GUARDRAIL_BLOCKS.inc()
    elif not results:
        m.ZERO_RESULTS.inc()
    if out.get("grounded") is False:
        m.GROUNDING_FAILURES.inc()

    m.SEARCHES.labels(req.mode, out.get("understood_by", "blocked")).inc()

    if usage:
        m.LLM_TOKENS.labels("input").inc(usage.input_tokens)
        m.LLM_TOKENS.labels("output").inc(usage.output_tokens)
        m.LLM_COST.inc(usage.cost_usd)
        for err in usage.errors:
            m.LLM_ERRORS.labels(err).inc()




    # -- Prepare the response body with the search results and metadata.
    body = SearchResponse(
        request_id=rid,
        answer=out.get("answer", ""),
        results=[ResultItem(boot=r.boot, score=r.score, sources=r.sources, evidence=r.evidence,
                            image_url=_image_url(r.boot, r.matched_image), matched_view=r.matched_view,
                            image_urls=["/" + quote(im.path, safe="/") for im in r.boot.images])
                 for r in results],
        clarifying_question=out.get("clarifying_question"),
        filters_applied=out["filters"].model_dump(exclude_none=True) if out.get("filters") else {},
        relaxed_filters=out.get("relaxed", []),
        tools_used=out.get("tools", []),
        understood_by=out.get("understood_by", "blocked"),
        grounded=out.get("grounded", True),
        variant="A",
        latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        llm={"calls": usage.calls, "input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens,
             "cost_usd": round(usage.cost_usd, 6), "latency_ms": round(usage.latency_ms, 1)} if usage else {},
        trace=out.get("trace", []),
    ).model_dump(mode="json")


    if req.use_cache and not out.get("blocked"):
        state.cache.set(key, body, settings.cache_ttl_s)

    return body

   

app.include_router(router)
app.include_router(router, prefix="/api", include_in_schema=False)
