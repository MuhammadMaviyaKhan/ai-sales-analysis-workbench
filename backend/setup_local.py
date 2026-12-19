"""Connect a fresh, local Langflow project to this checkout. Never print secrets."""
import json
from pathlib import Path
from dotenv import dotenv_values, set_key
import httpx

root = Path(__file__).resolve().parents[1]
env = root/"backend/.env"
config = dotenv_values(env)
if config.get("LANGFLOW_URL") != "http://127.0.0.1:7860":
    raise SystemExit("Configure remote instances manually.")
with httpx.Client(base_url="http://127.0.0.1:7860/api/v1/",trust_env=False,timeout=90) as client:
    def call(method,path,**kwargs):
        response=client.request(method,path,**kwargs)
        if not response.is_success:
            raise SystemExit(f"{path} returned HTTP {response.status_code}. Use the manual setup in README.")
        return response.json()

    tokens=call("POST","login",data={"username":config["LANGFLOW_SUPERUSER"],
                                     "password":config["LANGFLOW_SUPERUSER_PASSWORD"]})
    if tokens.get("access_token"):
        client.headers["Authorization"]="Bearer "+tokens["access_token"]
    if not config.get("LANGFLOW_FLOW_ID"):
        graph=json.loads((root/"langflow/sales_agent_flow.json").read_text(encoding="utf8"))
        flows=call("GET","flows/",params={"remove_example_flows":False})
        if isinstance(flows,dict):
            flows=flows["items"]
        match=next((f for f in flows if f["name"]==graph["name"]),None)
        if match is None:
            match=call("POST","flows/",json=graph)
        set_key(str(env),"LANGFLOW_FLOW_ID",str(match["id"]))
        print("Connected the local flow.")
    if not config.get("LANGFLOW_API_KEY"):
        created=call("POST","api_key/",json={"name":"Sales Workbench"})
        set_key(str(env),"LANGFLOW_API_KEY",created["api_key"])
        print("Saved the local Langflow key in the ignored backend environment file.")
