from fastapi import APIRouter, FastAPI, Request
from app import __version__
from app.api.schemas import SearchResponse
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.agent.graph import BootSearchAgent

settings = get_settings()

class AppState:
    agent: BootSearchAgent

state = AppState()


app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
                   allow_methods=["*"], allow_headers=["*"])


router = APIRouter()

# ------------------------------------------------------------------ health
@router.get("/health", tags=["ops"])
def health():
    return {"status": "ok", "version": __version__}

# ------------------------------------------------------------------ search
@router.get("/search", response_model=SearchResponse)
def search(req: SearchRequest, request: Request):
    # Implement the search logic here
    return {"results": []}  # Replace with actual search results





app.include_router(router)
app.include_router(router, prefix="/api", include_in_schema=False)
