"""All safety rules live here. MCP and Genie both call this."""
import hashlib, json, math, os, time, uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

load = lambda f: json.loads((Path(__file__).parent / "data" / f).read_text())
RESTAURANTS = {r["id"]: r for r in load("restaurants.json")}
DISHES = {d["id"]: d for d in load("dishes.json")}
HIGH_VALUE = 2000

class Refusal(Exception): pass

def dish_problem(u, d):
    ok = {"jain": d["jain_friendly"] and d["veg_type"] == "veg", "veg": d["veg_type"] == "veg",
          "eggetarian": d["veg_type"] != "nonveg", "nonveg": True}[u["diet"]]
    if not ok: return f'{d["name"]} breaks the {u["diet"]} diet'
    hit = set(d["allergens"]) & set(u["allergens"])
    if hit: return f'{d["name"]} contains {", ".join(sorted(hit))}'

def is_open(r):
    now = os.getenv("TWIGGY_TIME") or datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%H:%M")
    a, b = r["open_hours"].split("-")
    return r["is_open"] and (a <= now < b if a < b else now >= a or now < b)

def eta(u, r, prep):  # straight line at an assumed 20 km/h
    x = math.radians(r["lng"] - u["lng"]) * math.cos(math.radians(u["lat"]))
    y = math.radians(r["lat"] - u["lat"])
    return math.ceil(prep + math.hypot(x, y) * 6371 / 20 * 60)

def validate(u):
    if not u["cart"]: raise Refusal("Cart is empty")
    lines = [(DISHES[i], q) for i, q in u["cart"].items()]
    r = RESTAURANTS[lines[0][0]["restaurant_id"]]
    if not is_open(r): raise Refusal(f'{r["name"]} is closed')
    for d, _ in lines:
        if p := dish_problem(u, d): raise Refusal(p)
    return r, lines, sum(d["price"] * q for d, q in lines)

def set_item(u, dish_id, qty):
    if dish_id not in DISHES: raise Refusal("Unknown dish")
    if qty < 0: raise Refusal("Bad quantity")
    if qty == 0:
        u["cart"].pop(dish_id, None); return
    d = DISHES[dish_id]
    if p := dish_problem(u, d): raise Refusal(p)
    if not is_open(RESTAURANTS[d["restaurant_id"]]): raise Refusal("Restaurant is closed")
    if any(DISHES[i]["restaurant_id"] != d["restaurant_id"] for i in u["cart"]):
        raise Refusal("Cart has another restaurant's dishes; remove them first")
    u["cart"][dish_id] = qty

def fingerprint(u):
    return hashlib.sha256(json.dumps([u["lat"], u["lng"], sorted(u["cart"].items())]).encode()).hexdigest()

def preview(u):
    r, lines, total = validate(u)
    cid = str(uuid.uuid4())
    u["pending"] = {cid: [fingerprint(u), time.time() + 300]}
    return {"confirmation_id": cid, "total": total, "over_budget": total > u["budget"],
            "needs_high_value_confirm": total > HIGH_VALUE,
            "eta_minutes": eta(u, r, max(d["prep_minutes"] for d, _ in lines))}

def place(u, cid, confirm_high_value=False):
    c = u["pending"].get(cid)
    if not c or c[1] < time.time(): raise Refusal("Invalid or expired confirmation id")
    if c[0] != fingerprint(u): raise Refusal("Cart changed; preview again")
    _, _, total = validate(u)
    if total > HIGH_VALUE and not confirm_high_value: raise Refusal(f"Total ₹{total} needs a second confirmation")
    del u["pending"][cid]
    oid = str(uuid.uuid4())
    u["orders"][oid] = {"total": total, "placed": time.time(), "cancelled": False}
    u["cart"] = {}
    return oid

def status(o):  # simulator: derived from elapsed time, 1 minute per step
    if o["cancelled"]: return "CANCELLED"
    steps = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
    return steps[min(int((time.time() - o["placed"]) // 60), 4)]

def menu(u, rid):  # only dishes this user can eat; no descriptions
    keys = ("id", "name", "price", "spice_level", "allergens")
    return [{k: d[k] for k in keys} for d in DISHES.values()
            if d["restaurant_id"] == rid and not dish_problem(u, d)]

def search(u, cuisine="", veg_only=False, max_price=100000, min_rating=0, max_eta=1000):
    if cuisine.lower() in ("jain", "veg", "vegetarian", "vegan", "nonveg", "non-veg", "eggetarian"):
        cuisine = ""  # these are diets; the profile already filters by diet
    out = []
    for r in RESTAURANTS.values():
        if r["city"] != u["city"] or not is_open(r) or r["rating"] < min_rating: continue
        if cuisine and cuisine.lower() != r["cuisine"].lower(): continue
        etas = [eta(u, r, DISHES[d["id"]]["prep_minutes"]) for d in menu(u, r["id"])
                if d["price"] <= max_price and (not veg_only or DISHES[d["id"]]["veg_type"] == "veg")]
        if etas and min(etas) <= max_eta:
            out.append({k: r[k] for k in ("id", "name", "cuisine", "rating")} | {"eta_minutes": min(etas)})
    return sorted(out, key=lambda r: -r["rating"])[:10]

def cart_of(u):
    items = [{"dish_id": i, "name": DISHES[i]["name"], "qty": q, "price": DISHES[i]["price"]}
             for i, q in u["cart"].items()]
    return {"items": items, "total": sum(x["qty"] * x["price"] for x in items)}

def order(u, oid):
    if oid not in u["orders"]: raise Refusal("Order not found")
    o = u["orders"][oid]
    return {"order_id": oid, "status": status(o), "total": o["total"]}

def cancel(u, oid):
    if order(u, oid)["status"] not in ("PLACED", "ACCEPTED"): raise Refusal("Too late to cancel")
    u["orders"][oid]["cancelled"] = True
    return order(u, oid)
