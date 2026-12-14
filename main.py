from fastapi import Depends, FastAPI, Header, HTTPException

import phb_partner
import phb_symbolic

app = FastAPI()

MEMORY = {}

partner_registry = phb_partner.PartnerRegistry.from_env()
partner_limiter = phb_partner.PartnerRateLimiter()


def require_partner(
    authorization: str | None = Header(default=None),
) -> phb_partner.PartnerIdentity:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing partner bearer token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        identity = partner_registry.verify(token)
    except phb_partner.PartnerAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    if not partner_limiter.allow(identity):
        raise HTTPException(status_code=429, detail="Partner rate limit exceeded")
    return identity


@app.get("/")
def home():
    return {"status": "PHB v2.1 ONLINE"}

@app.get("/health")
def health():
    return {"status": "online", "service": "phb-api", "symbolic": phb_symbolic.VERSION}

@app.get("/symbolic")
@app.get("/api/symbolic")
def symbolic_catalog():
    return phb_symbolic.describe()

@app.get("/symbolic/vortex")
@app.get("/api/symbolic/vortex")
def symbolic_vortex(seed: str = "api"):
    return phb_symbolic.execute("VORTEX", {"seed": seed})

@app.post("/symbolic/{command}")
@app.post("/api/symbolic/{command}")
def symbolic_command(command: str, payload: dict | None = None):
    return phb_symbolic.execute(command, payload or {})


@app.get("/partner/me")
def partner_me(identity: phb_partner.PartnerIdentity = Depends(require_partner)):
    return {
        "partner": identity.partner,
        "display_name": identity.display_name,
        "tier": identity.tier,
        "tenant_id": identity.tenant_id,
        "email": identity.email,
        "free": True,
    }


@app.post("/partner/message")
def partner_message(
    data: dict,
    identity: phb_partner.PartnerIdentity = Depends(require_partner),
):
    user = data.get("user_id", f"partner:{identity.subject}")
    msg = data.get("message", "")
    MEMORY.setdefault(user, []).append(msg)
    return {
        "input": msg,
        "response": f"PHB v2.1 received: {msg}",
        "memory_size": len(MEMORY[user]),
        "kernel": "singleton_safe",
        "partner": identity.partner,
        "tier": identity.tier,
    }


@app.post("/partner/symbolic/{command}")
def partner_symbolic(
    command: str,
    payload: dict | None = None,
    identity: phb_partner.PartnerIdentity = Depends(require_partner),
):
    result = phb_symbolic.execute(command, payload or {})
    return {"partner": identity.partner, "tier": identity.tier, "result": result}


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
