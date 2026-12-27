import os, tempfile
os.environ["TWIGGY_DB"] = tempfile.mktemp()
from fastapi.testclient import TestClient
import core
from api import app

core.is_open = lambda r: r["is_open"]  # make the test independent of the time of day
c = TestClient(app)
cred = {"email": "a@b.com", "password": "password123"}
assert c.post("/signup", json=cred | {"profile": {"diet": "veg", "city": "Pune"}}).status_code == 200
h = {"Authorization": "Bearer " + c.post("/login", json=cred).json()["token"]}
rid = c.get("/restaurants", headers=h).json()[0]["id"]
dish = c.get(f"/restaurants/{rid}/menu", headers=h).json()[0]
assert c.put("/cart", headers=h, json={"dish_id": dish["id"]}).status_code == 200
cid = c.post("/orders/preview", headers=h).json()["confirmation_id"]
assert c.post("/orders", headers=h, json={"confirmation_id": cid}).json()["status"] == "PLACED"
assert c.post("/orders", headers=h, json={"confirmation_id": cid}).status_code == 400
print("API test passed")
