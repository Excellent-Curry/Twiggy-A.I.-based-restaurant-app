Architecture
```mermaid
flowchart LR
  U[User] --> G[genie.py on Streamlit]
  G <--> L[Gemini]
  G -->|MCP, signup, login| S[server.py]
  C[Other MCP clients] --> S
  A[api.py REST] --> R[core.py rules]
  S --> R
  R --> J[(data JSON)]
  S --> D[(SQLite)]
  A --> D
```
One rule layer. `core.py` checks diet, allergens, opening hours and confirmation for both MCP and REST.
Confirmation in code. `preview_order` issues an id that expires in 5 minutes, works once and is tied to the cart and location. A prompt cannot create a valid one.
User's yes. Genie's model has no `place_order` tool. The app places the order only after the user types a confirmation, twice above Rs 2,000.
Direct MCP clients rely on the confirmation id and `confirm_high_value`, which a client model could set itself.
Prompt injection. Restaurant descriptions are never returned by any tool.
Ask or act. The system prompt tells the model to ask one question when a request is vague or refers to something not in the cart.
Order status is derived from elapsed time, one stage per minute.
Storage. Users, carts and orders are in SQLite; a write lock prevents double placement. Passwords are hashed with scrypt.
Data model
`users(id, email, pw, data)`: `data` is JSON with diet, allergens, city, address, location, budget, cart, orders and pending confirmation.
`tokens(hash, user_id)`: hashed bearer tokens.
Restaurants and dishes are read from `data/*.json`.
Trade-offs
A JSON column is quick to build but hard to query across users.
SQLite is simple, but data is lost on hosts without a persistent disk.
Only explicit phrases count as "yes": safer, but some natural replies are missed.
Simulated order status needs no worker, but cannot push updates.
