import csv
import json
import os
from uuid import uuid4

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.schemas.request import Request
from backend.services.sales import ROOT, ACTIONS, parse, validate, calculate

load_dotenv(ROOT/"backend/.env")
app = FastAPI(title="Sales Workbench")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_ORIGIN","http://localhost:5173")],
                   allow_methods=["GET","POST"],allow_headers=["content-type"])


def settings():
    return (os.getenv("LANGFLOW_URL","http://127.0.0.1:7860").rstrip("/"),
            os.getenv("LANGFLOW_FLOW_ID"), os.getenv("LANGFLOW_API_KEY"))


@app.get("/api/health")
def health():
    return {"status":"ok","langflow_configured":all(settings())}


def preview(raw):
    try:
        rows = parse(raw)
        return {"rows":rows,"preview":calculate(rows,{"action":ACTIONS[1]})}
    except (ValueError,csv.Error) as error:
        raise HTTPException(422,str(error)) from None


@app.get("/api/sample-data")
def sample():
    return preview((ROOT/"sample_data/sales.csv").read_bytes())


@app.post("/api/upload")
def upload(file: UploadFile):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(422,"Choose a CSV file.")
    return preview(file.file.read(1_000_001))


@app.post("/api/analyze")
async def analyze(request: Request):
    try:
        request.rows = validate(request.rows)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from None
    url, flow, key = settings()
    if not all((url,flow,key)):
        raise HTTPException(503,"Configure LANGFLOW_FLOW_ID and LANGFLOW_API_KEY in backend/.env and restart FastAPI.")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(100,connect=5)) as client:
            response = await client.post(f"{url}/api/v1/run/{flow}?stream=false",headers={"x-api-key":key},
                json=dict(input_value=request.model_dump_json(), input_type="chat",output_type="chat",session_id=str(uuid4())))
            response.raise_for_status()
        result = json.loads(response.json()["outputs"][0]["outputs"][0]["results"]["message"]["text"])
        usage = result["api_usage"]
        if usage["model"] not in (0,1) or usage["search"] not in range(1+int(request.search)):
            raise ValueError
        if not result["success"]:
            return JSONResponse(result,status_code=502)
        if result["selected_action"] not in ACTIONS or usage["model"]!=1:
            raise ValueError
        return result
    except httpx.TimeoutException:
        raise HTTPException(504,"Langflow timed out. Check its logs before submitting again.") from None
    except httpx.HTTPError as exc:
        code = exc.response.status_code if isinstance(exc,httpx.HTTPStatusError) else "offline"
        raise HTTPException(502,f"Langflow unavailable ({code}). Check server, key and flow ID.") from None
    except (ValueError,TypeError,IndexError,KeyError):
        raise HTTPException(502,"Unexpected Langflow output. Check Chat Output and API usage.") from None
