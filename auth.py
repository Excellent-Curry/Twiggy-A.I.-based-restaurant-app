import hashlib, hmac, json, secrets, uuid
import core, db

def profile(b):
    """Validate profile fields. lat/lng are optional; default is the city centre."""
    if b["diet"] not in ("veg", "jain", "eggetarian", "nonveg"): raise core.Refusal("Unknown diet")
    near = [r for r in core.RESTAURANTS.values() if r["city"].lower() == b["city"].lower()]
    if not near: raise core.Refusal("City not served")
    return {"diet": b["diet"], "allergens": [a.lower() for a in b["allergens"]], "city": near[0]["city"],
            "address": str(b.get("address", "")), "budget": float(b.get("budget", 500)),
            "lat": float(b.get("lat") or sum(r["lat"] for r in near) / len(near)),
            "lng": float(b.get("lng") or sum(r["lng"] for r in near) / len(near))}

def hash_pw(pw, salt):
    return salt + ":" + hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()

def issue(c, uid):
    token = secrets.token_urlsafe(32)
    c.execute("INSERT INTO tokens VALUES(?,?)", (db.digest(token), uid))
    return token

def create_user(b, email=None, password=None):
    uid = str(uuid.uuid4())
    data = profile(b) | {"id": uid, "cart": {}, "orders": {}, "pending": {}}
    c = db.connect()
    pw = hash_pw(password, secrets.token_hex(16)) if password else None
    c.execute("INSERT INTO users VALUES(?,?,?,?)", (uid, email, pw, json.dumps(data)))
    return issue(c, uid)

def login(email, password):
    c = db.connect()
    row = c.execute("SELECT id, pw FROM users WHERE email=?", (email.lower(),)).fetchone()
    if not row or not hmac.compare_digest(hash_pw(password, row[1].split(":")[0]), row[1]):
        raise core.Refusal("Wrong email or password")
    return issue(c, row[0])
