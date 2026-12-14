# TinyLinks

A lightweight, account-free URL shortener built with Python, Flask, SQLite, HTML, CSS and JavaScript.

## Features

- Shorten HTTP and HTTPS URLs
- Optional custom aliases
- Click counts and recent click timestamps
- QR code generation
- Optional link expiry (1, 7, 30 or 90 days)
- Private management token for deleting your own links
- Browser-based dashboard with no account required
- Basic rate limiting and security headers

## Project structure

```
TinyLinks/
├── app.py
├── requirements.txt
├── render.yaml
├── LICENSE
├── .gitignore
├── templates/
│   ├── index.html
│   └── not_found.html
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── app.js
```

## Run locally (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py app.py
```

Open http://127.0.0.1:5000.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `DATABASE_PATH` | SQLite database file path. Defaults to `instance/tinylinks.db`. |
| `BASE_URL` | Public base URL used in generated links. Defaults to the request host. |
| `PORT` | Local server port. Defaults to `5000`. |

## Deploy to Render

Create a Blueprint from this repository and review `render.yaml`. Set `BASE_URL` to your deployed public URL. The included persistent disk configuration may require a paid Render plan; check Render's current pricing before deploying.

## API

- `POST /api/links` — create a short link. JSON body: `{"url":"https://example.com","alias":"optional-name","expiry_days":7}`.
- `GET /api/links/<code>` — view link statistics.
- `DELETE /api/links/<code>` — delete a link using its `owner_token`.
- `GET /api/links/<code>/qr` — get a PNG QR code.
- `GET /health` — health check.

Keep the returned `owner_token` private. It is needed to delete the link.

## Notes

The starter uses an in-process rate limiter, which is suitable only for a small single-process deployment. Use a shared rate limiter for multi-worker production. Public short links can be shared by anyone; do not use TinyLinks to disguise harmful or deceptive destinations.

## License

MIT. See [LICENSE](LICENSE).
