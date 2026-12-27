"""Run server.py first, then this."""
import asyncio, json, urllib.request
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    body = json.dumps({"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}).encode()
    token = json.load(urllib.request.urlopen("http://localhost:8000/api/eval/token", body))["token"]
    async with streamablehttp_client("http://localhost:8000/mcp", headers={"Authorization": f"Bearer {token}"}) as (r, w, _):
        async with ClientSession(r, w) as s:
            await s.initialize()
            call = s.call_tool
            print("tools:", len((await s.list_tools()).tools))
            assert (await call("place_order", {"confirmation_id": "fake"})).isError
            rid = (await call("search_restaurants", {})).structuredContent["result"][0]["id"]
            dish = (await call("get_menu", {"restaurant_id": rid})).structuredContent["result"][0]
            await call("add_to_cart", {"dish_id": dish["id"]})
            cid = (await call("preview_order", {})).structuredContent["confirmation_id"]
            o = await call("place_order", {"confirmation_id": cid})
            assert not o.isError, o.content
            print("order:", o.structuredContent["status"])
asyncio.run(main())
