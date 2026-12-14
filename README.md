# phb-api

Legacy standalone PHB API package. The maintained command center lives in
[`phb-ai-os`](https://github.com/jvoidial/phb-ai-os). This repo keeps the
original FastAPI service, the companion endpoint, kernel boot, and the
Docker/Procfile deployment.

## Layout

| Path | Purpose |
|---|---|
| `main.py` | Minimal FastAPI app: `GET /`, `POST /message` |
| `app.py` | Companion endpoint `POST /v1/companion` routed through `phb_runtime` |
| `run.sh` | Boots `phb/kernel/boot.py` |
| `phb/` | Kernel, supervisor, memory, and bridge packages |
| `Dockerfile`, `Procfile` | Container and platform deploy |
| `gcs/`, `services/`, `agents/` | Legacy modules and experiments |

## Run

```bash
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

Companion API:

```bash
uvicorn app:app --host 127.0.0.1 --port 8000
```

Container:

```bash
docker build -t phb-api .
docker run -p 8000:8000 phb-api
```

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | Status string |
| GET | `/health` | Health and symbolic protocol version |
| GET | `/symbolic` | Symbolic protocol catalog |
| GET | `/symbolic/vortex` | Deterministic vortex snapshot |
| POST | `/symbolic/{command}` | Execute a symbolic command |
| POST | `/message` | Echo with per-user in-memory history |
| POST | `/v1/companion` | Companion routing (`app.py`) |

## Symbolic protocol

`phb_symbolic` carries the bounded vortex, geometry, boundary, and ritual
vocabulary shared with the other PHB repos. Ritual names map to deterministic
software actions; they do not claim physical, medical, magical, or supernatural
effects.

```bash
curl -s localhost:8000/symbolic
curl -s 'localhost:8000/symbolic/vortex?seed=phone'
curl -s -X POST localhost:8000/symbolic/classify \
  -H 'content-type: application/json' \
  -d '{"text":"quantum healing"}'
```

See [docs/SYMBOLIC_PROTOCOL.md](docs/SYMBOLIC_PROTOCOL.md).

## Tests

```bash
python -m unittest discover -s tests
```

Smoke test after install:

```bash
curl -s localhost:8000/
curl -s -X POST localhost:8000/message \
  -H 'content-type: application/json' \
  -d '{"user_id":"a","message":"hi"}'
```

## Security

- `main.py` keeps messages in process memory only; a restart clears them.
- Bind to `127.0.0.1` unless authentication and TLS sit in front.
- Do not commit `.env`, tokens, or device identifiers.

## Related

- `phb-godcode-vortex`: signed mesh and engine
- `phb-ai-os`: FastAPI command center, WebSocket, dashboard
- `god-code-phb-system-AI-system`: memory and orchestration
- `phb-gcs-rootless_phone_system_0dayvoid`: security, vault, compatibility
