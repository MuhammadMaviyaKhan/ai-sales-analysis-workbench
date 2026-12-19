import json
from backend.services.sales import ROOT


def test_canvas():
    graph = json.loads((ROOT/"langflow/sales_agent_flow.json").read_text(encoding="utf8"))["data"]
    nodes = graph["nodes"]
    assert len(nodes)==9 and len(graph["edges"])==8
    assert nodes[0]["data"]["type"]=="ChatInput"
    assert nodes[-1]["data"]["type"]=="ChatOutput"
    for i,edge in enumerate(graph["edges"]):
        assert edge["source"]==nodes[i]["id"]
        assert edge["target"]==nodes[i+1]["id"]
        for key in ["sourceHandle","targetHandle"]:
            assert json.loads(edge[key].replace("œ",'"'))==edge["data"][key]
    for n in nodes[1:-1]:
        code = n["data"]["node"]["template"]["code"]["value"]
        assert code==(ROOT/"langflow/custom_components"/(n["data"]["type"]+".py")).read_text(encoding="utf8")
        compile(code,n["id"],"exec")
