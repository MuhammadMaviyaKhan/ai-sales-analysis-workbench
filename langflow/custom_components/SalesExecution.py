import json

from lfx.custom import Component
from lfx.io import MessageInput, Output
from lfx.schema.message import Message


class SalesExecution(Component):
    name = "SalesExecution"
    display_name = "Python Tool Execution"
    icon = "Workflow"
    inputs = [MessageInput(name="input_value", display_name="Input", required=True)]
    outputs = [Output(name="message", display_name="Result", method="process")]

    def process(self) -> Message:
        from backend.services.workflow import execute
        state = execute(json.loads(self.input_value.text))
        return Message(text=json.dumps(state, ensure_ascii=False, allow_nan=False))
