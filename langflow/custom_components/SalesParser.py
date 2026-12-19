import json

from lfx.custom import Component
from lfx.io import MessageInput, Output
from lfx.schema.message import Message


class SalesParser(Component):
    name = "SalesParser"
    display_name = "JSON Input Parser"
    icon = "Workflow"
    inputs = [MessageInput(name="input_value", display_name="Input", required=True)]
    outputs = [Output(name="message", display_name="Result", method="process")]

    def process(self) -> Message:
        from backend.services.workflow import parse_input
        state = parse_input(json.loads(self.input_value.text))
        return Message(text=json.dumps(state, ensure_ascii=False, allow_nan=False))
