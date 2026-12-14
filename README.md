# TinyLinks

A lightweight, account-free URL shortener built with Python, Flask, PostgreSQL (Supabase), HTML, CSS and JavaScript.

## Features

- Shorten HTTP and HTTPS URLs
- Optional custom aliases
- Click counts and recent click timestamps
- QR code generation
- Optional link expiry (1, 7, 30 or 90 days)
- Private management token for deleting your own links
- Browser-based dashboard with no account required
- Basic rate limiting and security headers
- PostgreSQL storage through Supabase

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

1. Create a Supabase project and copy its PostgreSQL connection string (URI).
2. In PowerShell, set the connection string for the current terminal:

```powershell
$env:DATABASE_URL = "YOUR_SUPABASE_POSTGRES_CONNECTION_STRING"
$env:BASE_URL = "http://127.0.0.1:5000"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py app.py
```

Open http://127.0.0.1:5000.

The app creates its `links` and `clicks` tables automatically on startup. You do not need to paste a SQL script into Supabase.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Supabase PostgreSQL connection string. Keep it private. |
| `BASE_URL` | Public base URL used in generated links. Set this to your Render URL. |
| `PORT` | Local server port. Defaults to `5000`. |

## Deploy to Render (free web service)

1. Push this repository to GitHub.
2. In Render, create a **New Web Service** and connect `anthonydev-1/TinyLinks`.
3. Choose the Free instance type.
4. Use the build command `pip install -r requirements.txt`.
5. Use the start command `gunicorn app:app`.
6. Add the environment variables:
   - `DATABASE_URL`: your Supabase PostgreSQL connection string.
   - `BASE_URL`: your deployed Render URL, for example `https://tinylinks.onrender.com`.
7. Deploy and wait for the `/health` check to pass.

You can also use the included `render.yaml` Blueprint. It asks you to provide `DATABASE_URL` and `BASE_URL` during setup.

### Supabase connection string

In Supabase, open your project and go to **Connect**. Choose the **Session pooler** connection option and copy its URI connection string. If the password contains special characters, use the password-encoded connection string supplied by Supabase or URL-encode those characters.

Add the connection string to Render as `DATABASE_URL`. Never put it in GitHub, frontend JavaScript, or a public README. Do not use a Supabase `service_role` key as the database password.

Render's free web service uses temporary local storage, but TinyLinks stores its data in Supabase PostgreSQL, so it does not depend on a Render disk.

## API

- `POST /api/links` — create a short link. JSON body: `{"url":"https://example.com","alias":"optional-name","expiry_days":7}`.
- `GET /api/links/<code>` — view link statistics.
- `DELETE /api/links/<code>` — delete a link using its `owner_token`.
- `GET /api/links/<code>/qr` — get a PNG QR code.
- `GET /health` — health check including database connectivity.

Keep the returned `owner_token` private. It is needed to delete the link.

## Notes

- The starter uses an in-process rate limiter, which is suitable only for a small single-process deployment. Use a shared rate limiter for a larger deployment.
- Supabase Free projects may pause after periods of inactivity. Check the current Supabase plan limits.
- Public short links can be shared by anyone; do not use TinyLinks to disguise harmful or deceptive destinations.

## License

MIT. See [LICENSE](LICENSE).
