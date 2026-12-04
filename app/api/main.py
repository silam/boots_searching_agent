from contextlib import asynccontextmanager
from fastapi import APIRouter, FastAPI, Request
from open_clip import transform
from app import __version__
from app.agent.llm import LLMClient
from app.api.schemas import SearchRequest, SearchResponse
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
    
router = APIRouter()

# ------------------------------------------------------------------ health
@router.get("/health", tags=["ops"])
def health():
    return {"status": "ok", "version": __version__}

# ------------------------------------------------------------------ search
@router.post("/search", response_model=SearchResponse)
def search(req: SearchRequest, request: Request):
    # Implement the search logic here
    images, image_hashes = [], []
    if req.image_base64:
        images.append(req.image_base64)
    if req.images_base64:
        images.extend(req.images_base64)



    # ---------------- run the agent
    out = state.agent.run(query=req.query, images=images, mode=req.mode, user_filters=req.filters,
                          top_k=req.top_k, variant="A")
    #print(out)
    return {"results": out.results if out.results else []}  # Replace with actual search results





app.include_router(router)
app.include_router(router, prefix="/api", include_in_schema=False)
