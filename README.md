### Github: https://github.com/silam/boots_searching_agent

#### run c:\dev\claud\boots_searching_agent\.venv\Scripts\Activate.ps1 to activate virtual Environment in Windows PowerShells

For authenticated Hugging Face model downloads during ingestion, set `HF_TOKEN` in
the project root `.env` file. Create a read token at https://huggingface.co/settings/tokens.
The ingestion script loads this file automatically; existing environment variables take
precedence. Keep the token private and do not commit `.env`.

### To import data into database: python .\scripts\ingest.py --source .\data\raw\catalog.json   

### Run: python -m uvicorn app.api.main:app --reload

### check its health: http://127.0.0.1:8000/api/health
```
{
"status": "ok",
"version": "1.0.0"
}
```


### ui:              ## run the Streamlit UI on :8501
```
	API_URL=$${API_URL:-http://localhost:8000} streamlit run ui/streamlit_app.py
```
