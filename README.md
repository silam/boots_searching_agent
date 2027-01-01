<div align="center">

# Boot Search Agent

**Find the right boots with words, pictures, or both.**

A multimodal search demo combining React and Streamlit storefronts, a FastAPI
backend, and an agent that brings keyword, semantic, and visual retrieval together.

[Get started](#quick-start-with-docker) · [Kubernetes](#local-kubernetes-with-kind) · [Architecture](#architecture) ·
[Search guide](#using-the-app) · [API](#api-reference) · [Known limitations](#known-limitations)

</div>

---

## At a glance

| | |
|---|---|
| **Search** | Describe a boot, enter an ID such as `BOOT-042`, or upload reference photos. |
| **Compare** | Switch between automatic, hybrid, keyword, semantic, and image search. |
| **Explore** | View ranked results, product details, source badges, evidence, and available photos. |
| **Run** | Start both frontends and the backend together with Docker Compose. |
| **Monitor** | Inspect application metrics in Prometheus and the provisioned Grafana dashboard. |

## Demo: http://ec2-52-20-18-113.compute-1.amazonaws.com:8501/
## Architecture

```mermaid
flowchart LR
    U["Shopper"] --> UI["React UI<br/>:8502"]
    U --> ST["Streamlit UI<br/>:8501"]
    UI -->|"HTTP requests"| API["FastAPI<br/>:8000"]
    ST -->|"HTTP requests"| API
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
| [React UI](ui/src/App.jsx) | Search inputs, filters, API calls, and result cards |
| [Streamlit UI](ui/streamlit_app.py) | Alternative search interface |
| [FastAPI service](app/api/main.py) | Search, catalog, health endpoints, and image serving |
| [Search agent](app/agent/graph.py) | Query understanding, retrieval planning, and answer generation |
| [Retrieval](app/retrieval/) | BM25, Qdrant vector search, and rank fusion |
| [Embeddings](app/embedding/) | Sentence Transformers for text and OpenCLIP for images |
| [Ingestion](app/ingestion/) | Catalog loading, text chunking, and vector indexing |

## Quick start with Docker

**Requirements:** Docker Desktop (or Docker Engine with Compose), internet
access for the initial image build and model downloads, and free ports `8000`,
`8501`, `8502`, `9090`, and `3000`. The embedding dependencies and models are
large.

1. Put the catalog photos under `data/raw/images`. They are no longer tracked
   in Git or included in the Docker image. See
   [image storage setup](docs/DEPLOY.md#catalog-images-in-s3) to upload them
   to S3 or download a local copy. Start Docker Desktop.
2. From the project root, run:

   ```powershell
   docker compose up --build
   ```

3. Open **[Streamlit](http://localhost:8501)** or **[React](http://localhost:8502)**.
   The **[API documentation](http://localhost:8502/docs)** is available through React.
4. Open **[Grafana](http://localhost:3000)** (`admin` / `admin` by default) and
   select the **Boot Search Agent** dashboard. Prometheus is available at
   **[localhost:9090](http://localhost:9090)** and scrapes the backend every
   15 seconds at `/metrics`.

The backend builds its search index at startup; both frontends wait until the
backend health check passes. The first startup can take several minutes while
models download and the catalog is indexed. A named `model-cache` volume
retains downloaded models between restarts. Prometheus and Grafana retain their
data in named volumes.

Compose also starts Redis for the search cache. Redis is accessible to the
backend at `redis://redis:6379/0` on the Compose network; it is not exposed
on the host. Cached data is temporary and is lost when the Redis container
is recreated. If Redis is unavailable when the backend initializes, the app
falls back to its in-memory cache. Check `/ready` for the active cache backend:

```powershell
Invoke-RestMethod http://localhost:8000/ready | Select-Object -ExpandProperty cache
```

For anything other than a local development environment, set
`GRAFANA_ADMIN_PASSWORD` in your `.env` file to a strong, unique password before
starting the stack. The `/metrics` endpoint is unauthenticated, so do not
expose the backend or monitoring ports publicly without appropriate network
access controls.

```powershell
docker compose logs -f backend   # Follow backend startup
docker compose down              # Stop and remove the containers
```

Compose runs Qdrant at `http://qdrant:6333` on its internal network, without
publishing its port on the host. Its storage is in the `qdrant-data` volume.
The backend **deletes and rebuilds its text and image collections on every
startup**, even though Qdrant's storage persists. Do not use those collections
for data that must be retained or share them with another running backend.
No manual ingestion step is needed for the bundled catalog. Outside Compose,
the default vector store is in memory.

### Optional configuration

Compose reads the following values from your shell or a project-root `.env`
file. To create one on Windows, run `Copy-Item .env.example .env`, then edit it
locally. Never commit credentials.

| Variable | Purpose | Default |
|---|---|---|
| `ENVIRONMENT` | `local` uses local settings; `production` requires Secrets Manager | See below |
| `EMBEDDING_BACKEND` | Embedding implementation | `clip` |
| `HF_TOKEN` | Optional Hugging Face token for authenticated model downloads | Empty |
| `ANTHROPIC_API_KEY` | Enables Anthropic query understanding and answer generation | Empty |
| `LLM_MODEL` | Anthropic model name | `claude-haiku-5-5` |
| `REDIS_URL` | Redis connection URL for the backend | `redis://redis:6379/0` |
| `AWS_SECRETS_MANAGER_SECRET_ID` | Backend secret name or ARN; required in production | Empty |
| `AWS_REGION` | AWS Region containing the backend secret | Empty |
| `S3_IMAGE_BUCKET` | Private S3 bucket containing catalog images; required in production | Empty |
| `PUBLIC_API_URL` | Browser-visible API URL for the Streamlit docs link | `http://localhost:8000` |
| `GRAFANA_ADMIN_USER` | Grafana administrator username | `admin` |
| `GRAFANA_ADMIN_PASSWORD` | Grafana administrator password | `admin` (local only) |

An Anthropic key is optional; API calls may incur charges. The `lite` embedding
implementation is currently empty, so use `clip`. The React frontend proxies API
and image requests to `http://backend:8000` inside the Compose network, so
the browser only needs access to the frontend port. Streamlit also calls
`http://backend:8000` inside the Compose network; set `PUBLIC_API_URL` to
the browser-accessible API URL when using its docs link from another computer.

Compose passes only the variables listed above into its services; other values
in `.env.example` are not automatically passed to the containers. Compose
sets `QDRANT_URL` to `http://qdrant:6333` regardless of the `.env` value. The
`.env` file is excluded from the Docker build context.
An empty `REDIS_URL` uses the Compose default. When running the backend outside
Compose, configure `REDIS_URL` separately with a reachable Redis address; the
Compose Redis service does not publish a host port.

For local runs, set `ENVIRONMENT=local` and keep local credentials in the
untracked project `.env`. Environment variables set in the process take
precedence. Compose reads `.env` itself and passes the listed variables to
the backend; direct Python runs load backend settings and `HF_TOKEN` from the
project-root `.env`.

For EC2 Compose, set `ENVIRONMENT=production`, `AWS_REGION`, and
`AWS_SECRETS_MANAGER_SECRET_ID` and `S3_IMAGE_BUCKET` as non-secret configuration.
The backend reads catalog images from S3 in production and uses the local
`data/raw/images` directory otherwise. Compose mounts the local directory
read-only via `compose.override.yaml`. The backend
does not read `.env` itself in production and fails startup if the secret
ID, Region, or secret retrieval is unavailable. Existing deployments with
no `ENVIRONMENT` set and a secret ID in the process environment continue
using Secrets Manager; without either, local behavior is used. Secrets present
in AWS override environment values; omitted keys retain environment/default
values. See [AWS Secrets Manager setup](docs/AWSSecretmanagerDoc.md).
This applies to the backend only; Grafana credentials are configured separately.

## Local Kubernetes with kind

This local-development setup uses [kind](https://kind.sigs.k8s.io/) to run
one Kubernetes control-plane node (the former "master") and ten worker nodes
as Docker containers. The manifests deploy the backend, React, Streamlit,
Redis, Qdrant, Prometheus, and Grafana in the `boot-search` namespace.

**Prerequisites:** Docker Desktop running with Linux containers, `kind`,
`kubectl`, sufficient disk space for the large backend image and model
downloads, and enough Docker memory for eleven nodes plus the application.
Ten workers are resource intensive; reduce the number of `worker` entries in
`k8s/kind-cluster.yaml` if necessary. Running other clusters at the same time
requires additional resources. All commands below run in PowerShell from the
project root.

1. Install kind and kubectl if needed. On Windows with WinGet:

   ```powershell
   winget install --id Kubernetes.kind --exact
   winget install --id Kubernetes.kubectl --exact
   ```

   Open a new terminal if the installed commands are not found.

2. Create the cluster and verify its nodes:

   ```powershell
   $KubeConfig = "$HOME\.kube\boots-k8s-config"
   kind create cluster --name boots-k8s --config .\k8s\kind-cluster.yaml --kubeconfig $KubeConfig --wait 5m
   kubectl --kubeconfig $KubeConfig get nodes
   ```

   This uses a separate kubeconfig so it does not change your current
   Kubernetes context. The output should show one control-plane and ten
   workers as `Ready`. If you open another terminal, set `$KubeConfig` there
   too. `boots-k8s` must not already exist.

3. Build the three local images, load them into the first worker, and label
   that worker for the application pods:

   ```powershell
   docker build --target backend -t boots-k8s-backend:local .
   docker build --target frontend -t boots-k8s-frontend:local .
   docker build --target streamlit -t boots-k8s-streamlit:local .
   kind load docker-image --name boots-k8s --nodes boots-k8s-worker boots-k8s-backend:local boots-k8s-frontend:local boots-k8s-streamlit:local
   kubectl --kubeconfig $KubeConfig label node boots-k8s-worker boots-search.local/app-images=true
   docker exec boots-k8s-worker mkdir -p /mnt/boots-catalog-images
   docker cp .\data\raw\images\. boots-k8s-worker:/mnt/boots-catalog-images
   ```

   The application images are loaded only onto this worker to avoid copying
   the large backend image to all ten workers. The other workers can run Redis,
   Qdrant, and monitoring pods. The local-image pods cannot move to another
   worker unless that worker is also loaded with the images and labeled.
   The last two commands copy the local catalog images to the kind worker,
   where the backend mounts them read-only. Repeat the copy after adding images.

4. Deploy and wait for the backend. The load-restrictor option lets Kustomize
   read the existing monitoring configuration from `monitoring/`.

   ```powershell
   kubectl kustomize .\k8s --load-restrictor LoadRestrictionsNone | kubectl --kubeconfig $KubeConfig apply -f -
   kubectl --kubeconfig $KubeConfig -n boot-search get pods -o wide
   kubectl --kubeconfig $KubeConfig -n boot-search rollout status deployment/backend --timeout=40m
   ```

   Initial model downloads and indexing can take several minutes. Inspect
   progress with `kubectl --kubeconfig $KubeConfig -n boot-search logs -f deployment/backend`.
   Check all services with `kubectl --kubeconfig $KubeConfig -n boot-search get pods,svc,pvc`.

5. Access services through local-only port forwarding. Run each command you
   need in a separate PowerShell window; keep that window open:

   ```powershell
   $KubeConfig = "$HOME\.kube\boots-k8s-config"
   kubectl --kubeconfig $KubeConfig -n boot-search port-forward svc/frontend 8502:8502
   kubectl --kubeconfig $KubeConfig -n boot-search port-forward svc/streamlit 8501:8501
   kubectl --kubeconfig $KubeConfig -n boot-search port-forward svc/backend 8000:8000
   kubectl --kubeconfig $KubeConfig -n boot-search port-forward svc/prometheus 9090:9090
   kubectl --kubeconfig $KubeConfig -n boot-search port-forward svc/grafana 3000:3000
   ```

   Open React at `http://localhost:8502`, Streamlit at
   `http://localhost:8501`, Prometheus at `http://localhost:9090`, and Grafana
   at `http://localhost:3000`. Grafana's local default login is `admin` /
   `admin`; change it when prompted. Forward the backend port as well to use
   Streamlit's browser-visible API docs link. Compose or another process may
   already occupy these ports; stop that port forward or use a different local
   port.

The backend runs as a single replica because it **deletes and rebuilds its
Qdrant collections on startup**. Do not share those collections with another
backend or scale this deployment until indexing is redesigned. Model cache,
Qdrant, Prometheus, and Grafana use persistent volume claims; Redis is
ephemeral. These local volumes survive pod restarts but are deleted with the
kind cluster. This is not a production or highly available deployment.

The default deployment uses the rule-based LLM fallback. To supply optional
`HF_TOKEN` or `ANTHROPIC_API_KEY`, create a Kubernetes Secret named
`backend-secrets` in `boot-search` with those key names; never commit secrets.
The Compose `.env` is not automatically imported.

### Check the kind cluster

Docker Desktop must be running. To check the node containers:

```powershell
docker ps -a --filter "label=io.x-k8s.kind.cluster=boots-k8s" --format "table {{.Names}}\t{{.Status}}"
```

Do not use the previously documented `docker stop` and `docker start`
commands to restart the nodes. Docker can reassign their IP addresses,
leaving Kubernetes components pointing at the old control-plane address.
There is currently no verified stop-and-restart procedure in this setup.

To check Kubernetes nodes and pods:

```powershell
$KubeConfig = "$HOME\.kube\boots-k8s-config"
kubectl --kubeconfig $KubeConfig get nodes
kubectl --kubeconfig $KubeConfig -n boot-search get pods
```

Stop an individual port forward with Ctrl+C. If the node-container list is
empty, the cluster has not been created or has been deleted; follow step 2
to create it.

To delete **only this cluster** and its local data when finished, run
`kind delete cluster --name boots-k8s`. This does not delete the Compose
volumes or other kind clusters.

## Run locally without Docker

The backend Docker image uses Python 3.14. For a local Windows PowerShell setup,
install Python 3.14 and Node.js 22 or later:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

In the first terminal, start the API and wait for startup to finish:

```powershell
python -m uvicorn app.api.main:app --reload
```

In a second terminal, install the frontend dependencies and start React:

```powershell
Set-Location ui
npm ci
npm run dev
```

Open [localhost:8502](http://localhost:8502). The Vite development server
proxies API and image requests to `http://localhost:8000`. Set `BACKEND_URL`
before starting Vite if the backend is elsewhere. Run `npm test` and
`npm run build` in `ui` to test and build the frontend.

To run Streamlit as well, activate the Python environment in a third terminal:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r ui\requirements.txt
python -m streamlit run ui\streamlit_app.py --server.port 8501
```

Open [localhost:8501](http://localhost:8501) for Streamlit. Both local UIs
default to the API at `http://localhost:8000`.

For local API and ingestion runs, the backend reads supported settings and
`HF_TOKEN` from the project-root `.env`; existing process environment
variables take precedence. UI processes use their own environment variables.
A separate ingestion run is not needed for the default in-memory backend.

## Using the app

1. Enter a description such as `waterproof hiking boots under $200`, an exact
   product ID, or select an example.
2. Optionally upload up to **five** photos of the same boot from different
   angles. In Streamlit, choose **Upload photos** to open the photo dialog,
   then load files or take a photo and confirm it. Camera access requires browser permission and HTTPS
   when accessing the app remotely (localhost also works).
3. Choose a search strategy and result count in the sidebar. You can also
   supply explicit category, color, waterproof, safety-toe, and maximum-price
   filters.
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
| `GET` | `/boots/{boot_id}/gallery` | List photo views and image URLs for one product |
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
The gallery endpoint returns a list of objects with `view` and `url` fields,
where each `url` is also relative to the API origin.

## Evaluate LLM answers

With `ANTHROPIC_API_KEY` set, run `python -m app.evaluation.llm_eval` from
the project root. RAGAS uses the configured Anthropic model and the search
engine's text embedder to score faithfulness and answer relevancy. Its
harmfulness score is binary (1 means harmful, 0 means not harmful). Both the
LLM judge and RAGAS summaries report 1 if any evaluated answer is harmful,
otherwise 0. Evaluation sends queries, answers and context
to Anthropic and may incur charges.

## Evaluate Recall@K

The offline evaluator measures the fraction of labeled relevant boot IDs in
the first K results:

```text
Recall@K = unique relevant boot IDs in the first K positions / all relevant boot IDs
```

Start the API, activate the local Python environment, and run from the project
root:

```powershell
python .\scripts\evaluate_recall.py --api-url http://localhost:8000 --k 3 5 10
```

The command prints JSON with each case's ranked IDs and scores, plus macro
averages over eligible cases. It requests one ranking per case at the largest
K and computes the smaller cutoffs from that ranking. K must be between 1 and
24. Cases with no relevant IDs have `null` recall and are counted separately;
API, validation, and snapshot errors cause the command to fail instead of
producing a partial success report.

The starter [evaluation dataset](evaluation/recall_cases.json) contains four
text queries: one exact ID and three cases labeled from the catalog's
structured attributes. It is a small example, **not** a representative
benchmark. Expand it with independently reviewed and complete relevant-ID
sets before using the scores to assess search quality. Image-query evaluation
is not yet supported.

To evaluate your own dataset, use `--cases path\to\cases.json` with the same
schema. `relevant_ids` must be exhaustive for each case; an empty list means
the case has no relevant products, not that it is unreviewed. Case filters
are sent explicitly to the API. The dataset pins a SHA-256 digest of the
normalized catalog; the evaluator checks the API catalog against it and
rejects unknown labeled IDs. When intentionally updating the catalog, review
the labels again and obtain the new digest from the local catalog:

```powershell
python -c "from app.evaluation.recall import catalog_digest; import json; from pathlib import Path; print(catalog_digest(json.loads(Path('data/raw/catalog.json').read_text(encoding='utf-8'))))"
```

The digest covers normalized product records, not image file contents or model
versions. Record the embedding models and search configuration separately
when comparing runs. The evaluator calls the real `/search` endpoint; if the
API has an LLM configured, requests can incur charges. Use approved,
non-sensitive queries and data.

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
- Streamlit's `cowboy` and `fashion` category filters are not valid backend
  category values and can cause request validation errors.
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
ui/             React frontend, components, and Streamlit app
Dockerfile      Backend and frontend image targets
compose.yaml    Backend and two frontend services
```


### To cleanup space if not enough space

docker system df -v


- Clean up Docker build cache
docker buildx prune -a -f

docker compose down


- Remove unused Docker resources:
docker system prune -a -f


- Check available space again:
docker system df