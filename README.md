<div align="center">

# Boot Search Agent

**Find the right boots with words, pictures, or both.**

A multimodal search demo combining a Streamlit storefront, a FastAPI backend,
and an agent that brings keyword, semantic, and visual retrieval together.

[Get started](#quick-start-with-docker) · [Architecture](#architecture) ·
[Kubernetes](#run-on-kubernetes-with-kind) · [Search guide](#using-the-app) ·
[API](#api-reference) · [Known limitations](#known-limitations)

</div>

---

## At a glance

| | |
|---|---|
| **Search** | Describe a boot, enter an ID such as `BOOT-042`, or upload reference photos. |
| **Compare** | Switch between automatic, hybrid, keyword, semantic, and image search. |
| **Explore** | View ranked results, product details, source badges, evidence, and available photos. |
| **Run** | Start the frontend and backend together with Docker Compose. |

## Architecture

```mermaid
flowchart LR
    U["Shopper"] --> UI["Streamlit UI<br/>:8501"]
    UI -->|"HTTP requests"| API["FastAPI<br/>:8000"]
    API --> A["LangGraph search agent"]
    A --> P["Parse query<br/>and select retrievers"]
    P --> K["BM25<br/>keyword search"]
    P --> T["Sentence Transformers<br/>text similarity"]
    P --> I["OpenCLIP<br/>image similarity"]
    T --> Q[("Qdrant<br/>text and image vectors")]
    I --> Q
    K --> R["Weighted reciprocal<br/>rank fusion"]
    Q --> R
    R --> G["Answer generation<br/>and grounding check"]
    G --> API
    C["Catalog JSON<br/>and local images"] --> IDX["Startup ingestion<br/>and indexing"]
    IDX --> K
    IDX --> Q
    L["Anthropic API<br/>(optional)"] -.-> P
    L -.-> G
```

### How a search works

1. **Prepare the catalog.** On backend startup, the app reads
   [`data/raw/catalog.json`](data/raw/catalog.json), validates products, and
   splits profiles, descriptions, and reviews into searchable text chunks.
   Existing image files are embedded separately.
2. **Choose a strategy.** The agent examines the query, selected mode, and
   uploaded images. Depending on the plan, it can use BM25, text-vector,
   image-vector, or CLIP text-to-image retrieval.
3. **Retrieve and rank.** Selected retrievers run in parallel. Weighted
   reciprocal rank fusion combines their rankings into product-level results.
   For multiple uploaded views, image retrieval keeps products present in
   every view's candidate list and averages their scores.
4. **Answer.** If configured, Anthropic can help interpret the query and
   generate an answer; otherwise the app uses rules and a template. A
   grounding check looks for certain unsupported product IDs, names, and
   prices and can replace the answer with the template.

The grounding check is a limited heuristic, not a guarantee that every claim is
correct. See [known limitations](#known-limitations) for current behavior.

### Main components

| Component | Responsibility |
|---|---|
| [Streamlit UI](ui/streamlit_app.py) | Search inputs, filters, API calls, and result cards |
| [FastAPI service](app/api/main.py) | Search, catalog, health endpoints, and image serving |
| [Search agent](app/agent/graph.py) | Query understanding, retrieval planning, and answer generation |
| [Retrieval](app/retrieval/) | BM25, Qdrant vector search, and rank fusion |
| [Embeddings](app/embedding/) | Sentence Transformers for text and OpenCLIP for images |
| [Ingestion](app/ingestion/) | Catalog loading, text chunking, and vector indexing |

## Quick start with Docker

**Requirements:** Docker Desktop (or Docker Engine with Compose), internet
access for the initial image build and model downloads, and free ports `8000`
and `8501`. The embedding dependencies and models are large.

1. Start Docker Desktop.
2. From the project root, run:

   ```powershell
   docker compose up --build
   ```

3. Open **[the app](http://localhost:8501)**. The
   **[API documentation](http://localhost:8000/docs)** is available separately.

The backend builds its search index at startup; the frontend waits until the
backend health check passes. The first startup can take several minutes while
models download and the catalog is indexed. A named `model-cache` volume
retains downloaded models between restarts.

```powershell
docker compose logs -f backend   # Follow backend startup
docker compose down              # Stop and remove the containers
```

The default vector store is **in memory** and is rebuilt on every backend
startup; the model cache is separate from the index. No manual ingestion step
is needed for the bundled catalog.

### Optional configuration

Compose reads the following values from your shell or a project-root `.env`
file. To create one on Windows, run `Copy-Item .env.example .env`, then edit it
locally. Never commit credentials.

| Variable | Purpose | Default |
|---|---|---|
| `EMBEDDING_BACKEND` | Embedding implementation | `clip` |
| `HF_TOKEN` | Optional Hugging Face token for authenticated model downloads | Empty |
| `ANTHROPIC_API_KEY` | Enables Anthropic query understanding and answer generation | Empty |
| `LLM_MODEL` | Anthropic model name | `claude-haiku-5-5` |
| `PUBLIC_API_URL` | Browser-visible base URL for the UI's API docs link | `http://localhost:8000` |

An Anthropic key is optional; API calls may incur charges. The `lite` embedding
implementation is currently empty, so use `clip`. The UI calls the backend at
`http://backend:8000` inside the Compose network. When accessing the UI from
another computer, set `PUBLIC_API_URL` to the externally reachable backend URL;
it changes the **docs link**, not the internal connection.

Compose passes only the variables listed above into its services; other values
in `.env.example`, including `QDRANT_URL`, are not automatically passed to the
containers. The `.env` file is excluded from the Docker build context.

## Run on Kubernetes with kind

This local example uses **kind** (Kubernetes in Docker) with one control-plane
node and one worker node. These nodes are Docker containers, not separate
physical machines. It is intended for learning and local development, not
public production deployment.

### Kubernetes architecture

```mermaid
flowchart TB
    Dev["Developer<br/>kubectl"] -->|"Kubernetes API"| CP
    Browser["Browser<br/>localhost:8501"] -->|"kubectl port-forward"| FS
    Docs["Browser: API docs<br/>localhost:8000"] -->|"kubectl port-forward"| BS

    subgraph Cluster["kind cluster: boots-search"]
        subgraph CP["Control-plane node"]
            API["API server"]
            Scheduler["Scheduler"]
            Controller["Deployment controllers"]
            Store[("etcd")]
            API --- Scheduler
            API --- Controller
            API --- Store
        end
        subgraph Worker["Worker node"]
            Kubelet["kubelet"]
            FP["Frontend Pod<br/>Streamlit :8501"]
            BP["Backend Pod<br/>FastAPI :8000<br/>in-memory Qdrant"]
            Cache[("Pod-local model cache")]
            BP --- Cache
        end
        FS["Frontend Service<br/>ClusterIP :8501"] --> FP
        FP -->|"http://backend:8000"| BS["Backend Service<br/>ClusterIP :8000"]
        BS --> BP
        Scheduler -. "assigns Pods" .-> Kubelet
    end
```

`kubectl` sends resource definitions to the API server. The Deployment
controllers maintain the requested Pods, and the scheduler places them on the
worker. The Services give the Pods stable internal names; port-forwarding
provides local browser access without exposing the Services publicly.

### 1. Prerequisites

- Docker Desktop running with Linux containers, plus `kubectl` and
  [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) on
  `PATH`. On Windows, kind can be installed with `winget install Kubernetes.kind`.
- Enough Docker memory and disk for a two-node cluster, large Python images,
  model downloads, and indexing. Internet access is needed for the initial
  build and model downloads.
- Free local ports `8000` and `8501`. Stop the Compose services first if they
  are using those ports: `docker compose down`.

The commands below use PowerShell and run from the project root. They use a
dedicated kubeconfig so they do not change your default Kubernetes context.
If `~\.kube\boots-search-config` or a kind cluster named `boots-search`
already exists, inspect it first rather than overwriting or deleting it.

### 2. Create the cluster and build images

```powershell
New-Item -ItemType Directory -Force "$HOME\.kube" | Out-Null
$env:KUBECONFIG = "$HOME\.kube\boots-search-config"
kind create cluster --name boots-search --config k8s\kind-cluster.yaml `
  --kubeconfig $env:KUBECONFIG --wait 5m
kubectl --context kind-boots-search get nodes

docker build --target backend -t boot-search-backend:local .
docker build --target frontend -t boot-search-frontend:local .
kind load docker-image boot-search-backend:local boot-search-frontend:local `
  --name boots-search --nodes boots-search-worker
```

You should see a `control-plane` node and a worker node. The image tags and
`imagePullPolicy: Never` in the manifests are for this local kind workflow;
images must be loaded onto the worker after each build. If you add workers,
load the images onto every node that can run the Pods.

### 3. Deploy and check readiness

```powershell
kubectl --context kind-boots-search apply -f k8s\app.yaml
kubectl --context kind-boots-search -n boot-search get deployments,pods,services -o wide
kubectl --context kind-boots-search -n boot-search rollout status deployment/backend --timeout=35m
kubectl --context kind-boots-search -n boot-search rollout status deployment/frontend --timeout=5m
```

The frontend can start before the backend. The backend is ready only after
model loading and catalog indexing; its startup probe allows up to 30 minutes.
The first run downloads models. To follow progress or diagnose a failure:

```powershell
kubectl --context kind-boots-search -n boot-search logs deployment/backend -f
kubectl --context kind-boots-search -n boot-search describe pod -l app=boot-search-backend
```

The model cache is an `emptyDir`: it survives a container restart within the
same Pod but is lost when that Pod is replaced. The Qdrant index is in memory
and is rebuilt on backend startup.

### 4. Open the application

Keep these commands running in **two separate terminals**, with the same
`KUBECONFIG` environment variable set in each:

```powershell
$env:KUBECONFIG = "$HOME\.kube\boots-search-config"
kubectl --context kind-boots-search -n boot-search port-forward service/frontend 8501:8501
```

```powershell
$env:KUBECONFIG = "$HOME\.kube\boots-search-config"
kubectl --context kind-boots-search -n boot-search port-forward service/backend 8000:8000
```

Open [localhost:8501](http://localhost:8501) for the UI and
[localhost:8000/docs](http://localhost:8000/docs) for the API. Stop each
port-forward with `Ctrl+C`.

### Optional: model credentials

The backend runs without credentials when its models can be downloaded
anonymously. To use a Hugging Face token or enable Anthropic, create the
optional `boot-search-secrets` Secret in the `boot-search` namespace. For
example, using files **outside the repository** containing only each token:

```powershell
kubectl --context kind-boots-search -n boot-search create secret generic boot-search-secrets `
  --from-file=HF_TOKEN=C:\secure\hf-token.txt `
  --from-file=ANTHROPIC_API_KEY=C:\secure\anthropic-key.txt
kubectl --context kind-boots-search -n boot-search rollout restart deployment/backend
```

Replace the example paths with your own; omit either `--from-file` argument if
it is not needed. Create the Secret after applying the namespace in step 3.
Pods read Secret environment variables at startup, so restart the backend
after creating or updating the Secret. Kubernetes Secrets need appropriate
access controls and encryption at rest in a real deployment; never commit
tokens or Secret manifests containing credentials.

### Update or remove

After code or catalog changes, rebuild and reload the images, then restart the
Deployments so running Pods use the new images:

```powershell
docker build --target backend -t boot-search-backend:local .
docker build --target frontend -t boot-search-frontend:local .
kind load docker-image boot-search-backend:local boot-search-frontend:local `
  --name boots-search --nodes boots-search-worker
kubectl --context kind-boots-search -n boot-search rollout restart deployment/backend deployment/frontend
kubectl --context kind-boots-search -n boot-search rollout status deployment/backend --timeout=35m
kubectl --context kind-boots-search -n boot-search rollout status deployment/frontend --timeout=5m
```

To remove **this local cluster**, stop the port-forwards, confirm the cluster
name with `kind get clusters`, then run:

```powershell
kind delete cluster --name boots-search --kubeconfig "$HOME\.kube\boots-search-config"
```

This deletes the named cluster and its Kubernetes resources. It does not
remove locally built Docker images.

## Run locally without Docker

The Docker image uses Python 3.14. For a local Windows PowerShell setup:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r ui\requirements.txt
```

In the first terminal, start the API and wait for startup to finish:

```powershell
python -m uvicorn app.api.main:app --reload
```

In a second terminal, activate the same environment and start the UI:

```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run ui\streamlit_app.py
```

Open [localhost:8501](http://localhost:8501). The UI defaults to the API at
`http://localhost:8000`.

For local API or UI processes, set optional environment variables in the
terminal **before** starting the process. The API does not automatically load
the project `.env` file. The standalone ingestion script does load it, but a
separate ingestion run is not needed for the default in-memory backend.

## Using the app

1. Enter a description such as `waterproof hiking boots under $200`, an exact
   product ID, or select an example.
2. Optionally upload up to **five** photos of the same boot from different
   angles.
3. Choose a search strategy and result count in the sidebar. You can also
   supply explicit category, color, waterproof, safety-toe, and maximum-price
   filters; see the category caveat below.
4. Select **Search**. Result cards show the product, score, contributing
   retrievers, and any available image or matching evidence.

| Strategy | Behavior |
|---|---|
| `auto` | Agent selects retrievers; can use the LLM for query understanding. |
| `hybrid` | Combines applicable keyword, semantic, and image retrievers. |
| `keyword` | Uses BM25, useful for exact IDs and terms. |
| `semantic` | Uses text-vector search and, when supported, CLIP text-to-image search. |
| `image` | Uses uploaded photos for image similarity. |

## API reference

Explore request and response schemas interactively at
[localhost:8000/docs](http://localhost:8000/docs). The catalog and search
routes also have `/api`-prefixed aliases.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service health and version |
| `GET` | `/ready` | Catalog counts, embedders, available tools, and LLM status |
| `GET` | `/boots` | List catalog products |
| `GET` | `/boots/{boot_id}` | Get one product |
| `POST` | `/search` | Search by text, images, and optional filters |
| `GET` | `/images/{path}` | Serve a catalog image |

Example from PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/search `
  -ContentType "application/json" `
  -Body '{"query":"steel toe work boots","mode":"hybrid","top_k":5}'
```

Each search result includes a `boot` object, score, contributing sources,
optional evidence, and image paths. `image_url` and `image_urls` are
**relative to the API origin**, for example
`/images/BOOT-005/side_right.png`. Resolve them against the API base URL
before requesting them.

## Catalog and indexing

Product records live in [`data/raw/catalog.json`](data/raw/catalog.json);
their image paths are relative to [`data/raw/`](data/raw/). The backend serves
existing image files through `/images` and indexes only files that exist.
After changing catalog data or photos, rebuild the Docker image and restart the
services with `docker compose up --build`.

The optional standalone ingestion command is:

```powershell
python .\scripts\ingest.py --source .\data\raw\catalog.json
```

With the default `:memory:` Qdrant setting, this separate process cannot
populate the API's in-memory index; the API indexes independently at startup.
The backend currently requests `recreate=True` during startup. **Do not point
it at shared or valuable Qdrant collections:** startup deletes and recreates
the configured text and image collections.

## Known limitations

- Query parsing can infer filters from text, but retrieval currently uses the
  explicit request filters rather than those inferred filters. Use the sidebar
  or API `filters` for constraints.
- The sidebar's `cowboy` and `fashion` category options are not valid backend
  category values and can cause request validation errors. The backend accepts
  `work`, `hiking`, `western`, `chelsea`, `rain`, and `logger`.
- The catalog-boot photo selector calls a gallery endpoint that the backend
  does not currently implement. Upload photos directly instead.
- Some catalog image paths do not have corresponding files; those photos cannot
  be displayed or indexed.
- The reflection node does not currently retry searches or relax filters.
  `session_id` and `use_cache` are accepted in requests, but the current search
  endpoint does not implement session-based variants or response caching.
- The app is a demo, not a hardened public deployment. The API does not
  currently enforce an API key, and search requests and image data are logged
  by the backend. Restrict network access and review logging before exposing it.

## Project layout

```text
app/
  agent/        Query understanding and LangGraph orchestration
  api/          FastAPI routes and request/response models
  core/         Settings, models, and search-engine initialization
  embedding/    Text and image embedding implementations
  guardrails/   Input and output checks
  ingestion/    Catalog loading, chunking, and indexing
  retrieval/    Keyword, vector, and fused search
data/raw/       Catalog and product images
scripts/        Standalone ingestion
tests/          Automated tests
ui/             Streamlit frontend and its dependencies
Dockerfile      Backend and frontend image targets
compose.yaml    Two-service deployment
k8s/            kind cluster configuration and Kubernetes resources
```
