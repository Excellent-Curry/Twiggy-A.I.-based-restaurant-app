# Architecture

    genie.py (Gemini) --> server.py (MCP) --> core.py --> data/*.json
    api.py (REST)  ------------------------> core.py
                                              db.py (SQLite), auth.py

- **One rule layer.** `core.py` checks diet, allergens, opening hours and confirmation for both MCP and REST.
- **Confirmation in code.** `preview_order` issues an id that expires in 5 minutes, works once and is tied to the cart and location. A prompt cannot create a valid one.
- **User's yes.** Genie's model has no `place_order` tool. The app places the order only after the user types a confirmation, twice above Rs 2,000.
  Direct MCP clients rely on the confirmation id and `confirm_high_value`, which a client model could set itself.
- **Prompt injection.** Restaurant descriptions are never returned by any tool.
- **Ask or act.** The system prompt tells the model to ask one question when a request is vague or refers to something not in the cart.
- **Order status** is derived from elapsed time, one stage per minute.
- **Storage.** Users, carts and orders are in SQLite; a write lock prevents double placement. Passwords are hashed with scrypt.
