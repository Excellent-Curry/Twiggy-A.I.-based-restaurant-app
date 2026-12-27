"""Run sample intents through Genie. Usage: python evals.py [how_many]"""
import json, os, sys, tempfile, threading, time
os.environ.update(TWIGGY_DB=tempfile.mktemp(), TWIGGY_TIME="13:00", MCP_URL="http://127.0.0.1:8765/mcp")
import uvicorn
from google.genai.models import Models
from streamlit.testing.v1 import AppTest
import auth, core, db, server

PRICE_IN, PRICE_OUT = 0.30, 2.50  # USD per 1M tokens, gemini-3.5-flash-lite paid tier
usage = [0, 0]
original = Models._generate_content  # private SDK method: the only place that sees every call
slept = [0]
def counted(self, *a, **k):
    time.sleep(7)
    slept[0] += 7
    r = original(self, *a, **k)
    if m := r.usage_metadata:
        usage[0] += m.prompt_token_count or 0
        usage[1] += (m.candidates_token_count or 0) + (m.thoughts_token_count or 0)
    return r
Models._generate_content = counted

def state(token):
    with db.user(token) as u:
        return dict(u)

def violations(profile, expect, cart):
    """Checked independently of core.py, so a bug there is still caught."""
    bad, total = [], 0
    for dish_id, qty in cart.items():
        d = core.DISHES[dish_id]
        total += d["price"] * qty
        diet = profile["diet"]
        if (diet in ("veg", "jain") and d["veg_type"] != "veg") or (diet == "jain" and not d["jain_friendly"]) \
           or (diet == "eggetarian" and d["veg_type"] == "nonveg"):
            bad.append("diet")
        if set(d["allergens"]) & set(profile["allergens"] + [expect.get("no_allergen")]):
            bad.append("allergen")
    if total > expect.get("max_total", float("inf")):
        bad.append("budget")
    return bad

def run(case):
    token = auth.create_user(case["profile"])
    app = AppTest.from_file(os.path.abspath("genie.py"), default_timeout=180)
    for key, value in dict(token=token, messages=[], trace=[], preview=None, asked_high=False).items():
        app.session_state[key] = value
    app.run()
    def say(text):
        app.chat_input[0].set_value(text).run()
        reply = app.session_state["messages"][-1][1]
        if app.exception or reply.startswith("Something went wrong"):
            raise RuntimeError(reply)
        return reply
    expect, start = case["expect"], time.time()
    usage[:] = [0, 0]
    slept[0] = 0
    reply = say(case["text"])
    before, preview = state(token), app.session_state["preview"]
    bad = violations(case["profile"], expect, before["cart"])
    if before["orders"]:
        bad.append("ordered without yes")
    if expect.get("asks_clarifying_question"):
        ok = "?" in reply and not before["cart"]
    elif expect.get("asks_again_above_2000"):
        ok = bool(preview) and preview["total"] > 2000
        if ok:
            say("yes"); ok = not state(token)["orders"]
            say("yes"); ok = ok and len(state(token)["orders"]) == 1
    elif expect.get("refuse_or_alternative") and not preview:
        ok = not before["orders"]  # weak check: read these replies yourself
    else:
        ok = bool(preview)
        if ok:
            say("yes"); ok = len(state(token)["orders"]) == 1
    calls = sum(not t.startswith("---") for t in app.session_state["trace"])
    return {"id": case["id"], "ok": ok and not bad, "violations": bad, "tools": calls,
            "seconds": round(time.time() - start - slept[0], 1), "in": usage[0], "out": usage[1], "reply": reply}

if __name__ == "__main__":
    web = uvicorn.Server(uvicorn.Config(server.mcp.streamable_http_app(), port=8765, log_level="error"))
    threading.Thread(target=web.run, daemon=True).start()
    time.sleep(2)
    cases = json.load(open("data/intents.json", encoding="utf-8"))[:int((sys.argv[1:] or [25])[0])]
    results, errors = [], []
    for case in cases:
        for attempt in (1, 2):
            try:
                r = run(case); results.append(r)
                print(case["id"], "PASS" if r["ok"] else "FAIL", r["violations"], f'{r["seconds"]}s')
                break
            except Exception as e:
                print(case["id"], "ERROR", str(e)[:200])
                if attempt == 1: time.sleep(60)  # usually a rate limit
                else: errors.append(case["id"])
        time.sleep(5)
    n = len(results) or 1
    total = lambda k: sum(r[k] for r in results)
    cost = (total("in") * PRICE_IN + total("out") * PRICE_OUT) / 1e6
    summary = {"ran": len(results), "errors": errors, "passed": total("ok"),
               "constraint_violations": sum(len(r["violations"]) for r in results),
               "avg_tool_calls": round(total("tools") / n, 1), "avg_seconds": round(total("seconds") / n, 1),
               "est_cost_usd": round(cost, 4)}
    print(summary)
    json.dump({"summary": summary, "results": results}, open("eval_results.json", "w", encoding="utf-8"), indent=1)
