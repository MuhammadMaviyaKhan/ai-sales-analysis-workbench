# AI Sales Analysis Workbench

PFTP Artificial Intelligence final project, Option 01. A fictional US hobby retailer can inspect shipped revenue, compare product lines and check national retail context separately before deciding what to promote.

## Architecture

~~~text
React + Vite · Tailwind · Lucide · Recharts
       │ /api/upload or /api/sample-data → FastAPI → Pandas preview
       │ /api/analyze
       ▼
FastAPI ── POST /api/v1/run/{flow_id}?stream=false ──► Langflow
  ▲        x-api-key, chat in/out, unique session         │
  │                                      Chat Input → JSON Input Parser
  │                                                        ↓
  │                                 Local Markdown retrieval → RAG Context
  │                                                        ↓
  │                                      Gemini Flash-Lite decision (≤1)
  │                                                        ↓
  │                                      Validated Python tool → Pandas
  │                                                        ↓
  │                                       Optional Exa Census query (≤1)
  └── JSON text from Chat Output ◄────────── JSON Result Formatter
~~~

The preview loads automatically without using a model. Run Analysis always calls Langflow. There is no substitute AI mode. The workflow runs the Python functions in backend/services inside the Langflow process. Keep this checkout available to both services.

## Windows installation

Use PowerShell from the repository root. Install [uv](https://docs.astral.sh/uv/getting-started/installation/), [Node.js](https://nodejs.org/) 22.12 or newer and Git. Prefer a short local path on Windows. Langflow has a large dependency tree. Allow time for downloads.

~~~powershell
uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv/Scripts/python.exe -r backend/requirements.txt
uv venv .venv --python 3.12
$env:UV_HTTP_TIMEOUT = "600"
$env:UV_CONCURRENT_DOWNLOADS = "3"
uv pip install --python .venv/Scripts/python.exe langflow==1.14.1 -r backend/requirements.txt
npm --prefix frontend ci
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
~~~

### 1. Langflow and credentials

Get a [Gemini key](https://aistudio.google.com/apikey) and an [Exa key](https://dashboard.exa.ai/). Check your account quotas before live requests. Put GEMINI_API_KEY and EXA_API_KEY in backend/.env. Keep GEMINI_MODEL=gemini-3.1-flash-lite unless your account requires another supported Flash-Lite ID. Exa is only needed for web results.

~~~powershell
.\start-flow.ps1
~~~

The launcher keeps Langflow settings in the ignored .runtime directory. It initializes LANGFLOW_SUPERUSER and a random LANGFLOW_SUPERUSER_PASSWORD in backend/.env if absent. Use those local credentials to sign in. Keep the password for future starts. If scripts are disabled, set these two entries yourself using a unique strong password, then run the following from the repository root.

~~~powershell
$env:PYTHONPATH = (Get-Location).Path
$env:LANGFLOW_CONFIG_DIR = Join-Path $PWD '.runtime'
$env:LANGFLOW_STORE_ENVIRONMENT_VARIABLES = 'false'
.\.venv\Scripts\langflow.exe run --host 127.0.0.1 --port 7860 --env-file backend/.env
~~~

Once http://127.0.0.1:7860/health responds, you can run `.\backend\.venv\Scripts\python.exe backend/setup_local.py` in another terminal to import the graph and create a local API key when the corresponding fields are blank. This helper is for a fresh local installation.

For manual setup, open http://127.0.0.1:7860. In a project, import langflow/sales_agent_flow.json via Upload or drag the JSON onto the project page. Inspect the nine connected nodes and allow the included custom Python code after reviewing it. The seven custom components are embedded and mirrored in langflow/custom_components. No component marketplace installation is needed. The server must have the repository root on PYTHONPATH. Do not use a remote public instance with private sales records.

Open Playground and send the entire contents of docs/playground.json as one chat message. Look for sales_decline_analysis, Classic Cars, $300 and usage 1/0. Save the flow. In Share → API access → v1 copy the flow ID into LANGFLOW_FLOW_ID. Generate a Langflow API key in Settings and set LANGFLOW_API_KEY. LANGFLOW_URL is the base origin only. Restart affected processes after editing environment variables.

### 2. API in another terminal

~~~powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
~~~

Check http://127.0.0.1:8001/docs and GET /api/health. Health reports local configuration, not provider connectivity. GET /api/sample-data and POST /api/upload (multipart field file) return normalized rows and a local preview. POST /api/analyze accepts the Playground JSON shape. The backend decodes outputs[0].outputs[0].results.message.text.

### 3. UI in a third terminal

~~~powershell
npm --prefix frontend run dev -- --port 5173 --strictPort
~~~

Visit http://localhost:5173. Vite proxies /api to port 8001. For a separate origin edit FRONTEND_ORIGIN and set VITE_API_BASE in frontend/.env to the public API base including /api. Never put keys in VITE variables. This is a local assessment app. Add authentication, TLS, upload limits and rate limiting before hosting. Treat Langflow history and traces as sensitive.

## Market context browser check

With the three services running and both provider keys configured, run the following from the project root in a fresh terminal. This submits one additional report question and verifies the Census links, unchanged sample total and request counts.

~~~powershell
Push-Location frontend
$env:LIVE_MARKET="1"
node browser.cjs
Remove-Item Env:LIVE_MARKET
Pop-Location
~~~

## CSV and calculation conventions

Use sample_data/sales.csv or supply one UTF-8 CSV up to 1 MB and 5,000 records. Required fields are ORDERDATE (YYYY-MM-DD), PRODUCTLINE, SALES (nonnegative USD, at most nine integer digits and two decimals), STATUS. Extra columns are discarded. The app does not support costs. Profit questions explain that cost data is needed. Export only the required fields.

Sales are summed in integer cents. Trimmed status must equal Shipped ignoring case. A month present only through cancelled records contributes zero when other shipped data exists. A month absent from the export cannot be assumed zero. For an observed month with no shipments of a particular line, that line contributes zero. Rankings use the selected period. Comparison bars and declines use its last two months. Change is current minus prior, divided by prior and multiplied by 100 for percent. A zero baseline has no percentage. Gaps are flagged.

The retriever scores Markdown sections by term overlap with extra weight on titles. Gemini receives the question, available month labels, search preference and top three excerpts. Only a validated decision can enter the tools. A report month selects a fixed public Census query. Raw questions, product names and rows never enter the Exa payload. No provider retries or second summarization. Counters record attempted HTTP calls, not billed usage. Search errors leave local results intact. Verify dates on returned Census links.

## Tests and assessment walkthrough

To verify the graph without provider keys, run `.\.venv\Scripts\python.exe langflow/check_flow.py`. This runs the exported graph in LFX and checks that the missing-credential response reaches Chat Output.

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run build
Push-Location frontend
node browser.cjs
Pop-Location
~~~

With all three services running and GEMINI_API_KEY blank, set `$env:CHECK_FLOW_CONNECTION='1'` before running browser.cjs to verify the actual Langflow HTTP path and missing-key message. Clear it with `Remove-Item Env:CHECK_FLOW_CONNECTION` before live tests.

Browser checks require Microsoft Edge plus running API and UI. Offline tests exercise calculations, graph structure, input errors, retrieval, transport contracts and request budgets using isolated test transports. For real provider checks, start all services with keys and run the following. This makes four separate API submissions and one browser submission, each with its own budget.

~~~powershell
$env:LIVE_TESTS="1"
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -k test_live -v
Push-Location frontend
node browser.cjs
Pop-Location
Remove-Item Env:LIVE_TESTS
~~~

1. Load the sample and ask the default loss question. Classic Cars falls from $1,000 to $700. The October $300 cancellation contributes nothing. Inspect the decline rule, retrieved excerpts and 1/0 usage.
2. Change the shipped $700 to $900 in a copy and drop it into the page. October rises from $2,710 to $2,910. Rerun to see a $100 loss.
3. Reload sample. Choose monthly trends, then product comparison. Inspect monthly_trend and product_line_comparison and compare the table shapes.
4. Ask about profit and an absent month. Remove STATUS from a copy to demonstrate validation.
5. Enable Search the Web and choose the official report example. Verify 1/1 usage, dated Census links and excerpts in Market context. Disable search and repeat for zero searches.

## Troubleshooting

- Failed downloads can be resumed by repeating the install commands. Use a longer UV_HTTP_TIMEOUT on slow connections.
- An import error for backend indicates a missing PYTHONPATH or wrong working directory. Rebuild the export with .venv/Scripts/python.exe langflow/build.py after changing stage definitions in the builder. Reimport and update the flow ID.
- For HTTP 401 or 404 verify the Langflow key and flow ID. For Gemini 403 or 429 check model access and quota. A timeout may still have consumed a request. Check logs before resubmitting.
- An empty market panel can mean the question did not request public information. Check warnings, Exa access and the report period.
- A blank preview usually means the API is unavailable. Check port 8001 and the Vite proxy.

## Submission

The [submission file](submission.txt) contains the student name and public repository URL for PFTP Option 01.

## References

- PFTP Artificial Intelligence Final Project student brief, pages 1, 2, 4 and 5 (provided separately).
- [Langflow flow API](https://docs.langflow.org/api-flows-run) and [official Basic Prompting starter](https://github.com/langflow-ai/langflow/blob/main/src/backend/base/langflow/initial_setup/starter_projects/Basic%20Prompting.json). The export adapts Langflow's standard Chat Input and Chat Output nodes under the [Langflow license](https://github.com/langflow-ai/langflow/blob/main/LICENSE).
- [Gemini 3.1 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite) and [structured outputs](https://ai.google.dev/gemini-api/docs/structured-output).
- [Exa Search API](https://exa.ai/docs/reference/search) and [US Census monthly retail trade](https://www.census.gov/retail/index.html).
- [Pandas grouping](https://pandas.pydata.org/docs/user_guide/groupby.html), [FastAPI uploads](https://fastapi.tiangolo.com/tutorial/request-files/) and [Recharts](https://recharts.org/).
