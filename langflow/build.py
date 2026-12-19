"""Regenerate the canvas from its standard chat nodes and local stage definitions."""
import json
from copy import deepcopy
from pathlib import Path

directory = Path(__file__).parent
target = directory/"sales_agent_flow.json"
source = target if target.exists() else directory.parent/".runtime-starter.log"
graph = json.loads(source.read_text(encoding="utf8"))["data"]
start, end = [next(n for n in graph["nodes"] if n["id"].startswith(t+"-"))
              for t in ["ChatInput","ChatOutput"]]
stages = [
    ("SalesParser","JSON Input Parser","parse_input"),
    ("SalesRetrieval","Reference Document Retrieval","references"),
    ("SalesContext","RAG Context","context"),
    ("SalesDecision","Language Model Decision · Gemini","decide"),
    ("SalesExecution","Python Tool Execution","execute"),
    ("SalesMarket","Optional Exa Web Search","market"),
    ("SalesFormatter","JSON Result Formatter","finish"),
]
nodes = [start]
for index,(name,title,method) in enumerate(stages):
    code = f'''import json

from lfx.custom import Component
from lfx.io import MessageInput, Output
from lfx.schema.message import Message


class {name}(Component):
    name = "{name}"
    display_name = "{title}"
    icon = "Workflow"
    inputs = [MessageInput(name="input_value", display_name="Input", required=True)]
    outputs = [Output(name="message", display_name="Result", method="process")]

    def process(self) -> Message:
        from backend.services.workflow import {method}
        state = {method}(json.loads(self.input_value.text))
        return Message(text=json.dumps(state, ensure_ascii=False, allow_nan=False))
'''
    (directory/"custom_components"/f"{name}.py").write_text(code,encoding="utf8")
    node = deepcopy(end)
    node["id"] = node["data"]["id"] = f"{name}-sale{index}"
    node["data"]["type"] = name
    spec = node["data"]["node"]
    template = spec["template"]
    template["code"]["value"] = code
    template["input_value"].update(input_types=["Message"],display_name="Input",info="",trace_as_input=False)
    output = spec["outputs"][0]
    output.update(method="process",display_name="Result",cache=False)
    node["data"]["node"] = dict(display_name=title,description=title,icon="Workflow",
        base_classes=["Message"],custom_fields={},field_order=["input_value"],outputs=[output],
        template={k:template[k] for k in ["_type","code","input_value"]},edited=True,
        is_input=False,is_output=False,tool_mode=False)
    nodes.append(node)
nodes.append(end)
edges=[]
for i,n in enumerate(nodes):
    n.update(position={"x":i*390,"y":60},selected=False)
    for key in ["positionAbsolute","measured","width","height"]:
        n.pop(key,None)
    if not i:
        continue
    prev = nodes[i-1]
    a,b = prev["id"],n["id"]
    sh = dict(dataType=prev["data"]["type"],id=a,name="message",output_types=["Message"])
    th = dict(fieldName="input_value",id=b,inputTypes=n["data"]["node"]["template"]["input_value"]["input_types"],type="str")
    u,v = [json.dumps(h,separators=(",",":")).replace('"','œ') for h in [sh,th]]
    edges.append(dict(id=f"reactflow__edge-{a}{u}-{b}{v}",source=a,target=b,sourceHandle=u,targetHandle=v,
                      data=dict(sourceHandle=sh,targetHandle=th),animated=False,selected=False))
flow = dict(name="Hobby Shop Sales Workbench",description="One Gemini decision, local Pandas tools and optional Census retrieval.",
            is_component=False,tags=[],data=dict(nodes=nodes,edges=edges,viewport=dict(x=20,y=60,zoom=0.38)))
target.write_text(json.dumps(flow,indent=2,ensure_ascii=False),encoding="utf8")
