"""Execute the real exported graph through LFX without issuing provider requests."""
import os
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
os.environ["GEMINI_API_KEY"] = ""
os.environ["EXA_API_KEY"] = ""
os.environ["LANGFLOW_DO_NOT_TRACK"] = "true"
from lfx.load.load import run_flow_from_json

result = run_flow_from_json(root/"langflow/sales_agent_flow.json",
                            (root/"docs/playground.json").read_text(encoding="utf8"))
assert "Set GEMINI_API_KEY" in str(result), str(result)[:800]
print("Langflow reached Chat Output with the expected missing-credential response.")
