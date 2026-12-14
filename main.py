from fastapi import FastAPI

import phb_symbolic

app = FastAPI()

MEMORY = {}

@app.get("/")
def home():
    return {"status": "PHB v2.1 ONLINE"}

@app.get("/health")
def health():
    return {"status": "online", "service": "phb-api", "symbolic": phb_symbolic.VERSION}

@app.get("/symbolic")
def symbolic_catalog():
    return phb_symbolic.describe()

@app.get("/symbolic/vortex")
def symbolic_vortex(seed: str = "api"):
    return phb_symbolic.execute("VORTEX", {"seed": seed})

@app.post("/symbolic/{command}")
def symbolic_command(command: str, payload: dict | None = None):
    return phb_symbolic.execute(command, payload or {})

@app.post("/message")
def message(data: dict):
    user = data.get("user_id", "anon")
    msg = data.get("message", "")

    if user not in MEMORY:
        MEMORY[user] = []

    MEMORY[user].append(msg)

    return {
        "input": msg,
        "response": f"PHB v2.1 received: {msg}",
        "memory_size": len(MEMORY[user]),
        "kernel": "singleton_safe"
    }
