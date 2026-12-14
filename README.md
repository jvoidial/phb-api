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
| `install.sh` | Installs requirements with the active python3 |
| `phb-api/run.sh` | Starts uvicorn on `127.0.0.1:8000` |
| `phb/` | Kernel, supervisor, memory, and bridge packages |
| `Dockerfile`, `Procfile` | Container and platform deploy |
| `gcs/`, `services/`, `agents/` | Legacy modules and experiments |

## Platform support

| Platform | Install | Run | Notes |
|---|---|---|---|
| Termux (Android) | `pkg install python` | `./phb-api/run.sh` | binds `127.0.0.1` |
| Linux | `sudo apt install python3 python3-venv` | `./phb-api/run.sh` | reference environment |
| macOS | `brew install python` | `./phb-api/run.sh` | Terminal.app or iTerm2 |
| Windows | Python 3.10+ from python.org | `py -m uvicorn main:app --host 127.0.0.1 --port 8000` | PowerShell or cmd |

The Ubuntu, macOS, and Windows runners in `.github/workflows/ci.yml` install
the requirements, run the tests, and start the API for a `/health` smoke test
on Python 3.10 and 3.12.

## Run

```bash
./install.sh          # installs requirements with the active python3
./phb-api/run.sh      # starts uvicorn on 127.0.0.1:8000
```

Set `PHB_HOST=0.0.0.0` only when a firewall or reverse proxy protects the port.
`PHB_PORT` changes the port.

Any platform without a POSIX shell:

```bash
python launch.py
python launch.py --host 0.0.0.0 --port 8080   # explicit public bind
```

Manual start:

```bash
python3 -m pip install -r requirements.txt
python3 -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Windows PowerShell:

```powershell
py -m pip install -r requirements.txt
py launch.py
```

Kernel boot (single-instance lock under `~/.phb`):

```bash
python3 phb/kernel/boot.py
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
| GET | `/partner/me` | Verified partner identity |
| POST | `/partner/message` | Partner message with identity and rate limit |
| POST | `/partner/symbolic/{command}` | Partner symbolic command |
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

## Partner access

Partner organizations can use the API without a PHB API key by presenting a
short-lived OIDC bearer token. The API verifies the signature, issuer,
audience, expiry, and tenant allowlist before accepting the request.

```bash
export PHB_PARTNER_CONFIG="$PWD/config/partners.json"
curl -s localhost:8000/partner/me \
  -H "Authorization: Bearer $PARTNER_OIDC_TOKEN"
```

Copy [`config/partners.example.json`](config/partners.example.json) and enable
only the tenants you intend to authorize. Do not authorize by email domain
alone. See [docs/PARTNER_ACCESS.md](docs/PARTNER_ACCESS.md).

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
