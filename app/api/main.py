import time
import uuid
from contextlib import asynccontextmanager
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from app import __version__
from app.agent.llm import LLMClient
from app.api.schemas import ResultItem, SearchRequest, SearchResponse
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.agent.graph import BootSearchAgent
from app.core.container import get_engine
from app.core.models import Filters
from app.embedding.factory import get_embedders
from app.retrieval.qdrant_store import QdrantStore
from app.retrieval.search_engine import SearchEngine

settings = get_settings()

class AppState:
    agent: BootSearchAgent

state = AppState()

# Application lifespan context for initializing the agent and search engine
# This context manager sets up the necessary components for the agent, including the embedding models,
# the Qdrant store, and the search engine, and then initializes the BootSearchAgent with these components.
@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = get_engine()
    state.agent = BootSearchAgent(engine, LLMClient(settings), settings)
    yield

app = FastAPI(title="Boot Searching Agent", version=__version__, lifespan=lifespan,
              description="Agentic multimodal boot search")

app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
                   allow_methods=["*"], allow_headers=["*"])


app.router.lifespan_context = lifespan

app.mount("/images", StaticFiles(directory=settings.raw_dir / "images"), name="images")
    
router = APIRouter()

# ------------------------------------------------------------------ health
@router.get("/health", tags=["ops"])
def health():
    return {"status": "ok", "version": __version__}


# ------------------------------------------------------------------ catalog
@router.get("/boots/{boot_id}", tags=["catalog"])
def get_boot(boot_id: str):
    boot = state.agent.engine.catalog.get(boot_id)
    if not boot:
        raise HTTPException(404, "Boot not found")
    return boot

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
        "llm": state.agent.llm.model if state.agent.llm.available else "disabled (rule-based fallback)"
        
    }

# ------------------------------------------------------------------ search
@router.post("/search", response_model=SearchResponse)
def search(req: SearchRequest, request: Request):
    t0 = time.perf_counter()
    # Swagger UI pre-fills string fields with the literal "string"; treat it and blanks as "no image".
    images = [i for i in [req.image_base64, *req.images_base64] if i and i.strip() and i.strip() != "string"]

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

    catalog = state.agent.engine.catalog
    results = []
    for r in out.get("results") or []:
        boot = catalog[r.boot_id]
        gallery = [f"/images/{im.path.removeprefix('images/')}" for im in boot.images]
        matched = f"/images/{r.matched_image.removeprefix('images/')}" if r.matched_image else None
        results.append(ResultItem(
            boot=boot, score=r.score, sources=r.sources, evidence=r.evidence,
            image_url=matched or (gallery[0] if gallery else None),
            matched_view=r.matched_view, image_urls=gallery))

    return SearchResponse(
        request_id=uuid.uuid4().hex, answer=out.get("answer", ""), results=results,
        filters_applied=req.filters.model_dump(exclude_none=True),
        tools_used=list((out.get("retriever_counts") or {}).keys()),
        understood_by="rules", variant="A", latency_ms=(time.perf_counter() - t0) * 1000)





app.include_router(router)
app.include_router(router, prefix="/api", include_in_schema=False)
