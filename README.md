Twiggy Genie
Food ordering through a Commerce API, an MCP server and a Gemini web agent, all in Python.
Live
Genie: ADD_STREAMLIT_URL
MCP: ADD_RENDER_URL/mcp
Test login: `demo@twiggy.test` / `demo12345`
The free server sleeps when idle, so the first request can be slow, and new accounts are lost on restart.
Environment variables are listed in `.env.example`; set them in your shell or host (the file is not loaded automatically).
Run
    python -m pip install -r requirements.txt
    python server.py                     # MCP at http://localhost:8000/mcp
    set GEMINI_API_KEY=your_key          # PowerShell: $env:GEMINI_API_KEY="your_key"
    python -m streamlit run genie.py     # second terminal
    python api.py                        # optional: http://localhost:8001/docs

Test token (PowerShell, server running)
    Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/eval/token -ContentType "application/json" -Body '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}'

Send it to `/mcp` as `Authorization: Bearer <token>`.
Evals
`python evals.py` runs 25 intents at a fixed 13:00.
The full run was not completed (Gemini rate limit). Only intents 1-3 were run:
Passed	Violations	Avg tool calls	Avg time	Est. total cost (paid-tier prices)
3/3	0	7.0	24.8 s	$0.015
The time may include delays added to stay under the rate limit. Three intents are too few to judge overall quality.
One failure and fix: intent 2 (Jain lunch) failed, and we traced it to "Jain" being searched as a cuisine, which returns nothing. `core.search` now ignores diet words as cuisines.
Known limits
MCP was tested with a Python client, not Claude Desktop, Cursor or Inspector.
Opening hours are in IST. `TWIGGY_TIME=HH:MM` simulates a time for local testing only.
ETA assumes straight-line travel at 20 km/h; the default location is the city centre.
No login rate limit, token expiry or logout.
No streaming, order-history preferences or live tracking push.
Feature status
Requirement	Status
M1 auth and profile	Sign up and log in; no profile editing in Genie
M2 commerce API	Done; `api.py` runs locally
M3 MCP server	8 tools; tested with the Python MCP client
M4 Genie	Done; multi-turn and clarifying questions rely on the model
M5 guardrails	Allergen, diet, confirmation and injection checks in code
M6 evals	Script done; only 3 of 25 intents run
G1-G3	Tool trace only; no streaming, preference memory or live push
AI usage log
I used Claude (Anthropic) throughout. Claude wrote most of the code and these documents: the safety rules, MCP server, database and auth, REST API, Genie UI, eval script and deployment changes. I chose Python and Gemini, ran the app locally, ran the evals, and reported the errors that led to fixes.
