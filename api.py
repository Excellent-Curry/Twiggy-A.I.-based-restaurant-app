"""Commerce API. Run: python api.py, then open http://localhost:8001/docs"""
import sqlite3
import uvicorn
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field
import auth, core, db

app = FastAPI(title="Twiggy Commerce API")
bearer = HTTPBearer()

def me(cred=Depends(bearer)):
    return cred.credentials

@app.exception_handler(core.Refusal)
def refused(_, e):
    return JSONResponse({"error": str(e)}, status_code=400)

class Profile(BaseModel):
    diet: str; city: str; allergens: list[str] = []; address: str = ""
    budget: float = 500; lat: float | None = None; lng: float | None = None
class Login(BaseModel):
    email: str; password: str = Field(min_length=8)
class Signup(Login):
    profile: Profile
class Item(BaseModel):
    dish_id: str; qty: int = 1
class Place(BaseModel):
    confirmation_id: str; confirm_high_value: bool = False

@app.post("/signup")
def signup(b: Signup):
    try:
        return {"token": auth.create_user(b.profile.model_dump(), b.email.lower(), b.password)}
    except sqlite3.IntegrityError:
        raise core.Refusal("Email already registered")

@app.post("/login")
def login(b: Login):
    return {"token": auth.login(b.email, b.password)}

@app.put("/profile")
def set_profile(b: Profile, t=Depends(me)):
    with db.user(t) as u:
        u.update(auth.profile(b.model_dump())); u["pending"] = {}
    return {"ok": True}

@app.get("/restaurants")
def restaurants(cuisine: str = "", veg_only: bool = False, max_price: int = 100000,
                min_rating: float = 0, max_eta: int = 1000, t=Depends(me)):
    with db.user(t) as u: return core.search(u, cuisine, veg_only, max_price, min_rating, max_eta)

@app.get("/restaurants/{rid}/menu")
def menu(rid: str, t=Depends(me)):
    with db.user(t) as u: return core.menu(u, rid)

@app.put("/cart")
def set_item(b: Item, t=Depends(me)):
    with db.user(t) as u:
        core.set_item(u, b.dish_id, b.qty); return core.cart_of(u)

@app.get("/cart")
def cart(t=Depends(me)):
    with db.user(t) as u: return core.cart_of(u)

@app.post("/orders/preview")
def preview(t=Depends(me)):
    with db.user(t) as u: return core.preview(u)

@app.post("/orders")
def place(b: Place, t=Depends(me)):
    with db.user(t) as u:
        return core.order(u, core.place(u, b.confirmation_id, b.confirm_high_value))

@app.get("/orders/{oid}")
def track(oid: str, t=Depends(me)):
    with db.user(t) as u: return core.order(u, oid)

@app.delete("/orders/{oid}")
def cancel(oid: str, t=Depends(me)):
    with db.user(t) as u: return core.cancel(u, oid)

if __name__ == "__main__":
    uvicorn.run(app, port=8001)
