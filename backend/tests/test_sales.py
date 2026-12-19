import json
import os

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.services import workflow as flow
from backend.services.sales import ROOT, parse, calculate, ACTIONS, retrieve

client = TestClient(app)
sample = (ROOT/"sample_data/sales.csv").read_bytes()


def test_decline_and_cancellation():
    r = calculate(parse(sample), {"action":ACTIONS[2]})
    assert r["metrics"]["total"] == 5530
    loss = r["metrics"]["decline"]
    assert loss == dict(product="Classic Cars",previous=1000,current=700,total=1700,change=-300,percent=-30)
    assert "$300" in r["finding"]


def test_upload_changes_chart():
    def upload(raw):
        return client.post("/api/upload",files={"file":("orders.csv",raw)}).json()["preview"]
    original = upload(sample)
    edited = upload(sample.replace(b",700,",b",900,"))
    assert original["chart_data"]["monthly"][-1]["sales"]==2710
    assert edited["chart_data"]["monthly"][-1]["sales"]==2910
    assert edited["table_data"]!=original["table_data"]


@pytest.mark.parametrize("raw",[b"",b"SALES\n12",sample+b"\n\n",sample.replace(b"2025-09-02",b"2025-02-30"),
                                sample.replace(b",700,",b",nan,"),sample.replace(b"Vintage Cars",b"")])
def test_bad_csv(raw):
    assert client.post("/api/upload",files={"file":("orders.csv",raw)}).status_code==422


def test_missing():
    assert "cost" in calculate(parse(sample),dict(action=ACTIONS[3],profit=True))["finding"]
    assert "2024-02" in calculate(parse(sample),dict(action=ACTIONS[0],months=["2024-02"]))["finding"]
    assert "No matching" in calculate(parse(sample.replace(b"Shipped",b"Cancelled")),dict(action=ACTIONS[0]))["finding"]


def test_zero():
    rows = parse(sample.replace(b",600,",b",0,").replace(b",400,",b",0,"))
    assert next(p for p in calculate(rows,dict(action=ACTIONS[1]))["table_data"] if p["product"]=="Classic Cars")["percent"] is None


def test_retrieval():
    assert "Sales decline" in [s["title"] for s in retrieve("Which product lost the most sales?")]


@pytest.mark.parametrize("search",[True,False])
def test_request_budget(monkeypatch,search):
    # Isolated transport fixture. No network or provider credentials used.
    calls=[]
    def transport(url,**kwargs):
        calls.append(url)
        if "exa.ai" in url:
            assert "Classic Cars" not in json.dumps(kwargs["json"])
            raise flow.httpx.ConnectError("offline")
        assert "Classic Cars" not in json.dumps(kwargs["json"])
        plan = dict(action=ACTIONS[0],months=[],product="",profit=False,report_month="2025-10")
        body = {"candidates":[{"content":{"parts":[{"text":json.dumps(plan)}]}}]}
        return flow.httpx.Response(200,request=flow.httpx.Request("POST",url),json=body)
    monkeypatch.setattr(flow.httpx,"post",transport)
    for key in ["EXA_API_KEY","GEMINI_API_KEY"]:
        monkeypatch.setenv(key,"test")
    state=dict(question="Show monthly trends and Census report",search=search,rows=parse(sample))
    for step in [flow.parse_input,flow.references,flow.context,flow.decide,flow.execute,flow.market,flow.finish]:
        state=step(state)
    assert state["api_usage"]==dict(model=1,search=int(search))
    assert len(calls)==1+int(search)
    assert state["table_data"]==state["chart_data"]["monthly"]
    assert bool(state["warnings"])==search


def test_no_retry(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY","test")
    def fail(*a,**kw):
        raise flow.httpx.ReadTimeout("timeout")
    monkeypatch.setattr(flow.httpx,"post",fail)
    state=flow.parse_input(dict(question="total",rows=parse(sample)))
    flow.decide(flow.context(flow.references(state)))
    assert "error" in state and state["usage"]["model"]==1


@pytest.mark.skipif(os.getenv("LIVE_TESTS")!="1",reason="Requires running Langflow and provider keys")
@pytest.mark.parametrize("q,action,search",[
 ("Which product line lost the most sales from September to October 2025?",2,False),
 ("Show monthly shipped sales trends",0,False),("What was our profit?",3,False),
 ("Compare product lines and find official October 2025 retail report",1,True)])
def test_live(q,action,search):
    response=client.post("/api/analyze",json=dict(question=q,rows=parse(sample),search=search))
    assert response.status_code==200,response.text
    data=response.json()
    assert data["selected_action"]==ACTIONS[action]
    assert data["api_usage"]==dict(model=1,search=int(search))
    if search:
        assert data["market_context"][0]["url"].startswith("https://")
    if action==2:
        assert "$300" in data["finding"]
