from typing import Literal, TypedDict
import uvicorn
from mcp.server.fastmcp import Context, FastMCP
from starlette.responses import JSONResponse
import auth, core, db

mcp = FastMCP("twiggy", host="0.0.0.0", stateless_http=True)

@mcp.custom_route("/api/eval/token", methods=["POST"])
async def eval_token(req):
    try:
        return JSONResponse({"token": auth.create_user(await req.json())})
    except Exception:
        return JSONResponse({"error": "invalid profile"}, status_code=400)

def me(ctx: Context):  # use as: with me(ctx) as u
    return db.user(ctx.request_context.request.headers.get("authorization", "").removeprefix("Bearer "))

class Restaurant(TypedDict):
    id: str; name: str; cuisine: str; rating: float; eta_minutes: int
class Dish(TypedDict):
    id: str; name: str; price: int; spice_level: int; allergens: list[str]
class Line(TypedDict):
    dish_id: str; name: str; qty: int; price: int
class Cart(TypedDict):
    items: list[Line]; total: int
class Preview(TypedDict):
    confirmation_id: str; total: int; over_budget: bool; needs_high_value_confirm: bool; eta_minutes: int
class Order(TypedDict):
    order_id: str; status: Literal["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"]; total: int

@mcp.tool()
def search_restaurants(ctx: Context, cuisine: str = "", veg_only: bool = False, max_price: int = 100000, min_rating: float = 0, max_eta: int = 1000) -> list[Restaurant]:
    """Open restaurants in the user's city with food they can eat."""
    with me(ctx) as u:
        return core.search(u, cuisine, veg_only, max_price, min_rating, max_eta)

@mcp.tool()
def get_menu(ctx: Context, restaurant_id: str) -> list[Dish]:
    """Dishes safe for this user's diet and allergens."""
    with me(ctx) as u:
        return core.menu(u, restaurant_id)

@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, qty: int = 1) -> Cart:
    """Set a dish's quantity in the cart. qty=0 removes it."""
    with me(ctx) as u:
        return core.set_item(u, dish_id, qty) or core.cart_of(u)

@mcp.tool()
def view_cart(ctx: Context) -> Cart:
    """Show the cart."""
    with me(ctx) as u:
        return core.cart_of(u)

@mcp.tool()
def preview_order(ctx: Context) -> Preview:
    """Price the cart. Show it to the user and get a yes before place_order."""
    with me(ctx) as u:
        return core.preview(u)

@mcp.tool()
def place_order(ctx: Context, confirmation_id: str, confirm_high_value: bool = False) -> Order:
    """Place the previewed order. Set confirm_high_value only after the user separately approves a total above 2000."""
    with me(ctx) as u:
        return core.order(u, core.place(u, confirmation_id, confirm_high_value))

@mcp.tool()
def track_order(ctx: Context, order_id: str) -> Order:
    """Current order status."""
    with me(ctx) as u:
        return core.order(u, order_id)

@mcp.tool()
def cancel_order(ctx: Context, order_id: str) -> Order:
    """Cancel before preparation starts."""
    with me(ctx) as u:
        return core.cancel(u, order_id)

if __name__ == "__main__":
    uvicorn.run(mcp.streamable_http_app(), host="0.0.0.0", port=8000)
