import json
import httpx
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.services.sales import ACTIONS, calculate


def test_langflow_contract(monkeypatch):
    client = TestClient(app)
    assert client.get("/api/health").json()["status"]=="ok"
    rows=client.get("/api/sample-data").json()["rows"]
    submission=dict(rows=rows, question="Show trends", search=False)
    monkeypatch.setenv("LANGFLOW_FLOW_ID","flow")
    monkeypatch.setenv("LANGFLOW_URL","http://localhost:7860")
    monkeypatch.setenv("LANGFLOW_API_KEY","test")
    seen=[]
    async def post(self,url,**kw):
        seen.append(url)
        assert kw["headers"]["x-api-key"]=="test"
        body=kw["json"]
        assert body["input_type"]==body["output_type"]=="chat"
        assert json.loads(body["input_value"])==submission
        result=calculate(rows,dict(action=ACTIONS[0]))
        result["api_usage"]["model"]=1
        message={"text":json.dumps(result)}
        payload={"outputs":[{"outputs":[{"results":{"message":message}}]}]}
        return httpx.Response(200,request=httpx.Request("POST",url),json=payload)
    monkeypatch.setattr(httpx.AsyncClient,"post",post)
    response=client.post("/api/analyze",json=submission)
    assert response.json()["metrics"]["total"]==5530
    assert seen==["http://localhost:7860/api/v1/run/flow?stream=false"]
    assert client.post("/api/analyze",json=dict(submission,search="false")).status_code==422
