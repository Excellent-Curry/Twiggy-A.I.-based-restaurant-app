# Twiggy Genie

Food ordering through a Commerce API, an MCP server and a Gemini web agent, all in Python.

## Run
    python -m pip install -r requirements.txt
    python server.py                     # MCP at http://localhost:8000/mcp
    set GEMINI_API_KEY=your_key          # PowerShell: $env:GEMINI_API_KEY="your_key"
    python -m streamlit run genie.py     # second terminal
    python api.py                        # optional: http://localhost:8001/docs

## Test token (PowerShell, server running)
    Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/eval/token -ContentType "application/json" -Body '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}'

Send it to `/mcp` as `Authorization: Bearer <token>`.

## Evals
`python evals.py` runs 25 intents at a fixed 13:00.

**The full run was not completed (Gemini rate limit).** Only intents 1-3 were run:

| Passed | Violations | Avg tool calls | Avg time | Est. total cost (paid-tier prices) |
|---|---|---|---|---|
| 3/3 | 0 | 7.0 | 24.8 s | $0.015 |

The time may include delays added to stay under the rate limit. Three intents are too few to judge overall quality.

One failure and fix: intent 2 (Jain lunch) failed, and we traced it to "Jain" being searched as a cuisine, which returns nothing. `core.search` now ignores diet words as cuisines.

## Known limits
- Not deployed. MCP was tested with a Python client, not Claude Desktop, Cursor or Inspector.
- Opening hours are in IST. `TWIGGY_TIME=HH:MM` simulates a time for local testing only.
- ETA assumes straight-line travel at 20 km/h; the default location is the city centre.
- No login rate limit, token expiry or logout.
- No streaming, order-history preferences or live tracking push.
