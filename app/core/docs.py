"""API documentation: OpenAPI metadata + a custom, themed Swagger UI page.

Everything here is presentation only - no business logic.
"""
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

from app.core.config import settings

DESCRIPTION = """
**Book diagnostic tests at labs and imaging centres, pay for them, and let a signed, idempotent
webhook confirm the booking.** Built for the EVE Healthcare SDE-intern assignment with
FastAPI, PostgreSQL, Redis and Docker.

### Try it in 60 seconds
1. Click **Authorize** (top right) and sign in as a demo patient - *username* is the e-mail:
   `patient@example.com` / `Patient12345`.
2. `GET /api/v1/centres` -> pick a centre, then `GET /api/v1/centres/{id}/tests` -> pick a test.
3. `POST /api/v1/bookings` with a **future** `appointment_datetime`. It starts as `PENDING` and locks the price.
4. `POST /api/v1/payments?simulate=success` with the booking id. A signed webhook fires in the background.
5. `GET /api/v1/bookings/{id}` a second later -> **`CONFIRMED`**. Replay the webhook and nothing changes.

### Demo accounts
| Role | E-mail | Password | Can do |
|---|---|---|---|
| Patient | `patient@example.com` | `Patient12345` | book, pay, cancel own bookings |
| Staff | `staff@example.com` | `Staff12345` | + manage centres, tests and prices |
| Admin | `admin@example.com` | `Admin12345` | everything staff can |

These are public demo accounts on a throw-away database - do not enter real personal data.

### Booking lifecycle
| From | Event | To |
|---|---|---|
| `PENDING` | webhook `SUCCESS` | `CONFIRMED` |
| `PENDING` | webhook `FAILED` | `FAILED` |
| `PENDING` / `CONFIRMED` | user cancels | `CANCELLED` |
| `CONFIRMED` / `FAILED` / `CANCELLED` | any later webhook | unchanged (`outcome: IGNORED`) |

### Engineering guarantees
- **No double-booking / double-processing** - `SELECT ... FOR UPDATE` row locks + a unique `event_id` ledger.
- **Idempotent webhook** - replays return `200 already_processed`; signatures are HMAC-SHA256.
- **Price lock** - a booking keeps the price it was created with even if the centre changes it later.
- **Money is `Decimal`** end to end (no float rounding), rendered as JSON numbers.
- **Redis cache fails open** - if Redis is down the API keeps serving from the database.
- **Rate limiting** on auth and payment endpoints (`429` with a normal error body).

### Error format
Every non-2xx response has the same shape, and the `request_id` matches the `X-Request-ID` response header:
```json
{ "error": { "code": "not_found", "message": "Booking not found", "request_id": "3f2b...", "details": null } }
```
"""

TAGS_METADATA = [
    {"name": "Auth", "description": "Sign up, log in and inspect the current user. Tokens are JWTs (HS256)."},
    {
        "name": "Diagnostic Centres",
        "description": "Labs and imaging centres. Public search; staff manage centres and per-centre prices. "
        "List responses are cached in Redis.",
    },
    {
        "name": "Diagnostic Tests",
        "description": "The global test catalogue (CBC, Lipid Profile, MRI ...). Public read, staff write.",
    },
    {
        "name": "Bookings",
        "description": "Create, list, read and cancel your own bookings. The price is locked at creation.",
    },
    {
        "name": "Payments",
        "description": "Simulated payment initiation. The result arrives later through the signed webhook.",
    },
    {
        "name": "Webhooks",
        "description": "Provider callback endpoint. Authenticated by HMAC signature, safe to retry, row-locked.",
    },
    {"name": "Health", "description": "Liveness plus database / cache status for orchestrators."},
]

CONTACT = {
    "name": "Parth Mishra",
    "url": "https://github.com/parthmishra9942",
}

LICENSE = {"name": "MIT", "url": "https://opensource.org/licenses/MIT"}

SWAGGER_PARAMETERS = {
    "docExpansion": "list",
    "deepLinking": True,
    "displayRequestDuration": True,
    "filter": True,
    "persistAuthorization": True,
    "tryItOutEnabled": True,
    "defaultModelsExpandDepth": 0,
    "defaultModelExpandDepth": 2,
    "syntaxHighlight": {"theme": "monokai"},
}

FAVICON = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
    "%3Crect width='32' height='32' rx='8' fill='%230b1020'/%3E"
    "%3Cpath d='M16 6v20M6 16h20' stroke='%232dd4bf' stroke-width='5' stroke-linecap='round'/%3E%3C/svg%3E"
)

CSS = """
:root{
  --bg:#0b1020; --surface:#121a30; --surface-2:#0f1730; --border:#243052; --text:#e6ebf5; --muted:#93a1c0;
  --accent:#2dd4bf; --accent-ink:#04201c; --get:#38bdf8; --post:#34d399; --put:#fbbf24; --delete:#f87171; --patch:#a78bfa;
}
html{background:var(--bg)}
body{margin:0;background:radial-gradient(1200px 500px at 70% -10%,#13335a55,transparent),var(--bg);
  color:var(--text);font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.eve-nav{display:flex;align-items:center;gap:16px;padding:14px 28px;border-bottom:1px solid var(--border);
  background:#0b1020cc;backdrop-filter:blur(8px);position:sticky;top:0;z-index:50}
.eve-logo{display:flex;align-items:center;gap:10px;font-weight:700;letter-spacing:.2px;color:var(--text)}
.eve-logo i{width:28px;height:28px;border-radius:8px;background:linear-gradient(135deg,#14b8a6,#38bdf8);
  display:grid;place-items:center;color:#04201c;font-style:normal;font-weight:900}
.eve-chip{font-size:12px;padding:3px 10px;border-radius:999px;border:1px solid var(--border);color:var(--muted)}
.eve-chip.live{color:#34d399;border-color:#1f5f4a;background:#0d2a22}
.eve-chip.live:before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:#34d399;margin-right:6px}
.eve-spacer{flex:1}
.eve-nav a{color:var(--muted);text-decoration:none;font-size:14px}
.eve-nav a:hover{color:var(--accent)}
.eve-stack{max-width:1460px;margin:0 auto;padding:18px 28px 0;display:flex;flex-wrap:wrap;gap:8px}
.eve-stack span{font-size:12px;padding:4px 11px;border-radius:8px;background:var(--surface);border:1px solid var(--border);color:var(--muted)}
.swagger-ui .wrapper{max-width:1460px;padding:0 28px}
.swagger-ui,.swagger-ui .info .title,.swagger-ui .info p,.swagger-ui .info li,.swagger-ui .info table,
.swagger-ui .opblock-tag,.swagger-ui .opblock-summary-description,.swagger-ui .opblock .opblock-summary-path,
.swagger-ui table thead tr td,.swagger-ui table thead tr th,.swagger-ui .parameter__name,.swagger-ui .parameter__type,
.swagger-ui .response-col_status,.swagger-ui .response-col_description,.swagger-ui label,.swagger-ui .model-title,
.swagger-ui .tab li,.swagger-ui h1,.swagger-ui h2,.swagger-ui h3,.swagger-ui h4,.swagger-ui h5,
.swagger-ui .opblock-description-wrapper p,.swagger-ui .opblock-external-title,.swagger-ui .opblock-section-header h4,
.swagger-ui .responses-inner h4,.swagger-ui .responses-inner h5,.swagger-ui .model,.swagger-ui .renderedMarkdown p,
.swagger-ui .renderedMarkdown li,.swagger-ui section.models h4,.swagger-ui .dialog-ux .modal-ux-header h3,
.swagger-ui .dialog-ux .modal-ux-content h4,.swagger-ui .dialog-ux .modal-ux-content p,.swagger-ui .scheme-container .schemes>label,
.swagger-ui .opblock .opblock-section-header>label,.swagger-ui .response-control-media-type__title,
.swagger-ui .prop-format,.swagger-ui .prop-type{color:var(--text)}
.swagger-ui .info{margin:28px 0 18px}
.swagger-ui .info .title{font-size:36px;font-weight:800;letter-spacing:-.5px}
.swagger-ui .info .title small{background:#0d2a22;color:#34d399;border:1px solid #1f5f4a;top:-6px}
.swagger-ui .info .title small.version-stamp{background:#13213f;color:#7dd3fc;border-color:#243052}
.swagger-ui .info a,.swagger-ui .renderedMarkdown a{color:var(--accent)}
.swagger-ui .info h3,.swagger-ui .info .renderedMarkdown h3,.swagger-ui .markdown h3{margin-top:22px;border-bottom:1px solid var(--border);padding-bottom:6px;color:var(--text)!important}
.swagger-ui .info code,.swagger-ui .renderedMarkdown code{background:#0f1c3a;color:#7dd3fc;border:1px solid #1d2a4d;
  border-radius:6px;padding:1px 6px;font-size:.88em}
.swagger-ui .info pre{background:#0a1226;border:1px solid var(--border);border-radius:10px;padding:14px;overflow:auto}
.swagger-ui .info pre code{background:none;border:0;padding:0;color:#cbd5e1}
.swagger-ui .info table{border-collapse:collapse;margin:10px 0 18px;width:100%;background:var(--surface);
  border:1px solid var(--border);border-radius:10px;overflow:hidden}
.swagger-ui .info table th,.swagger-ui .info table td{padding:9px 14px;border-bottom:1px solid var(--border);text-align:left}
.swagger-ui .info table th{background:#16213f;color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.6px}
.swagger-ui .info table tr:last-child td{border-bottom:0}
.swagger-ui .scheme-container{background:var(--surface);box-shadow:none;border:1px solid var(--border);
  border-radius:12px;margin:0 0 20px;padding:16px 20px}
.swagger-ui .btn{box-shadow:none;border-radius:8px;font-weight:600}
.swagger-ui .btn.authorize{color:var(--accent);border-color:var(--accent);background:transparent}
.swagger-ui .btn.authorize svg{fill:var(--accent)}
.swagger-ui .btn.execute{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
.swagger-ui .btn.try-out__btn,.swagger-ui .btn.cancel{color:var(--text);border-color:var(--border);background:transparent}
.swagger-ui .btn-clear{color:var(--muted)}
.swagger-ui .opblock-tag{border-bottom:1px solid var(--border);font-size:20px;font-weight:700}
.swagger-ui .opblock-tag small{color:var(--muted)}
.swagger-ui .opblock-tag:hover{background:#ffffff08}
.swagger-ui .opblock{border-radius:12px;box-shadow:none;margin:0 0 10px}
.swagger-ui .opblock .opblock-summary{border-bottom:0;padding:6px 10px}
.swagger-ui .opblock .opblock-summary-method{border-radius:8px;min-width:70px;font-weight:800;text-shadow:none;color:#06121f}
.swagger-ui .opblock.opblock-get{background:#38bdf812;border-color:var(--get)}
.swagger-ui .opblock.opblock-get .opblock-summary-method,.swagger-ui .opblock.opblock-get .tab-header .tab-item.active h4 span:after{background:var(--get)}
.swagger-ui .opblock.opblock-post{background:#34d39912;border-color:var(--post)}
.swagger-ui .opblock.opblock-post .opblock-summary-method{background:var(--post)}
.swagger-ui .opblock.opblock-put{background:#fbbf2412;border-color:var(--put)}
.swagger-ui .opblock.opblock-put .opblock-summary-method{background:var(--put)}
.swagger-ui .opblock.opblock-delete{background:#f8717112;border-color:var(--delete)}
.swagger-ui .opblock.opblock-delete .opblock-summary-method{background:var(--delete)}
.swagger-ui .opblock.opblock-patch{background:#a78bfa12;border-color:var(--patch)}
.swagger-ui .opblock.opblock-patch .opblock-summary-method{background:var(--patch)}
.swagger-ui .opblock .opblock-section-header{background:#0b1226;box-shadow:none;border-bottom:1px solid var(--border)}
.swagger-ui .opblock-body pre.microlight{background:#0a1226!important;border-radius:10px}
.swagger-ui .opblock-description-wrapper,.swagger-ui .opblock-external-docs-wrapper,.swagger-ui .opblock-title_normal{color:var(--text)}
.swagger-ui .opblock-summary-path__deprecated{color:var(--muted)}
.swagger-ui .opblock-summary-control:focus{outline:none}
.swagger-ui .opblock .opblock-summary-description{color:var(--muted)}
.swagger-ui .opblock-summary-path{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:15px}
.swagger-ui input[type=text],.swagger-ui input[type=password],.swagger-ui input[type=search],.swagger-ui input[type=email],
.swagger-ui input[type=file],.swagger-ui textarea,.swagger-ui select{background:var(--surface-2);color:var(--text);
  border:1px solid var(--border);border-radius:8px;box-shadow:none}
.swagger-ui input:focus,.swagger-ui textarea:focus,.swagger-ui select:focus{outline:none;border-color:var(--accent)}
.swagger-ui .filter .operation-filter-input{background:var(--surface);border:1px solid var(--border);margin:6px 0 18px}
.swagger-ui table tbody tr td{border-bottom:1px solid var(--border)}
.swagger-ui .parameter__name.required:after{color:#fb7185}
.swagger-ui .parameter__in,.swagger-ui .parameter__extension,.swagger-ui .markdown p,.swagger-ui .markdown pre,
.swagger-ui .renderedMarkdown pre{color:var(--muted)}
.swagger-ui .responses-table .response-col_links{color:var(--muted)}
.swagger-ui .response-col_status{font-weight:700}
.swagger-ui .highlight-code .microlight{background:#0a1226!important}
.swagger-ui .copy-to-clipboard{background:var(--surface)}
.swagger-ui section.models{background:var(--surface);border:1px solid var(--border);border-radius:12px}
.swagger-ui section.models.is-open h4{border-bottom:1px solid var(--border)}
.swagger-ui section.models .model-container{background:#0a1226;border-radius:10px;margin:8px 14px}
.swagger-ui .model-box{background:transparent}
.swagger-ui .model .property.primitive{color:var(--muted)}
.swagger-ui .model-toggle:after{filter:invert(1)}
.swagger-ui svg:not(:root){fill:var(--muted)}
.swagger-ui .opblock-tag svg,.swagger-ui .opblock-summary svg,.swagger-ui .authorization__btn svg{fill:var(--text)}
.swagger-ui .dialog-ux .modal-ux{background:var(--surface);border:1px solid var(--border);border-radius:14px;box-shadow:0 20px 60px #000a}
.swagger-ui .dialog-ux .modal-ux-header{border-bottom:1px solid var(--border)}
.swagger-ui .dialog-ux .backdrop-ux{background:#000a}
.swagger-ui .auth-container{border-bottom:1px solid var(--border)}
.swagger-ui .loading-container .loading:after{color:var(--muted)}
.swagger-ui .errors-wrapper{background:#3b0d18;border:1px solid #7f1d1d}
.swagger-ui .errors-wrapper .errors h4,.swagger-ui .errors-wrapper hgroup h4{color:#fecaca}
.swagger-ui .live-responses-table .response-col_status{color:var(--accent)}
.eve-foot{max-width:1460px;margin:30px auto;padding:20px 28px;border-top:1px solid var(--border);color:var(--muted);font-size:13px}
.eve-foot a{color:var(--accent)}
::-webkit-scrollbar{width:10px;height:10px}::-webkit-scrollbar-thumb{background:#243052;border-radius:8px}
"""


def _nav() -> str:
    return f"""
<header class="eve-nav">
  <div class="eve-logo"><i>+</i> EVE Diagnostics API</div>
  <span class="eve-chip live">Live</span>
  <span class="eve-chip">v{settings.app_version}</span>
  <span class="eve-chip">OpenAPI 3.1</span>
  <div class="eve-spacer"></div>
  <a href="/redoc">ReDoc</a>
  <a href="/openapi.json">openapi.json</a>
  <a href="/health">Health</a>
  <a href="{settings.repo_url}" target="_blank" rel="noopener">GitHub</a>
</header>
<div class="eve-stack">
  <span>FastAPI</span><span>PostgreSQL 16</span><span>SQLAlchemy 2 (async)</span><span>Redis cache (fail-open)</span>
  <span>JWT auth</span><span>HMAC webhooks</span><span>Alembic</span><span>Docker</span><span>pytest</span>
</div>
"""


FOOTER = f"""
<footer class="eve-foot">
  Built by <a href="https://github.com/parthmishra9942" target="_blank" rel="noopener">Parth Mishra</a> for the
  EVE Healthcare SDE-intern assignment &middot;
  <a href="{settings.repo_url}" target="_blank" rel="noopener">Source code</a> &middot;
  Free-tier host: the first request after idle can take ~30-60 s to wake the service.
</footer>
"""


def swagger_ui_page(openapi_url: str = "/openapi.json") -> HTMLResponse:
    base = get_swagger_ui_html(
        openapi_url=openapi_url,
        title=f"{settings.app_name} - API docs",
        swagger_ui_parameters=SWAGGER_PARAMETERS,
        swagger_favicon_url=FAVICON,
        oauth2_redirect_url=None,
    )
    html = base.body.decode()
    html = html.replace("</head>", f"<style>{CSS}</style></head>", 1)
    html = html.replace("<body>", f"<body>{_nav()}", 1)
    html = html.replace("</body>", f"{FOOTER}</body>", 1)
    return HTMLResponse(html)
