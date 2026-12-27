import hashlib, json, os, sqlite3
from contextlib import contextmanager
import core

def connect():
    c = sqlite3.connect(os.getenv("TWIGGY_DB", "twiggy.db"), timeout=10, isolation_level=None)
    c.execute("CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE, pw TEXT, data TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS tokens(hash TEXT PRIMARY KEY, user_id TEXT)")
    return c

digest = lambda t: hashlib.sha256(t.encode()).hexdigest()

@contextmanager
def user(token):
    """Load one user, save on success. The write lock stops double orders."""
    c = connect()
    try:
        c.execute("BEGIN IMMEDIATE")
        row = c.execute("SELECT u.id, u.data FROM users u JOIN tokens t ON t.user_id=u.id WHERE t.hash=?",
                        (digest(token),)).fetchone()
        if not row: raise core.Refusal("Missing or invalid token")
        u = json.loads(row[1])
        yield u
        c.execute("UPDATE users SET data=? WHERE id=?", (json.dumps(u), row[0]))
        c.execute("COMMIT")
    finally:
        c.close()  # an uncommitted change is rolled back
