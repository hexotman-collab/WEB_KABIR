# FF Tools — Vercel deployment

## Project files

- `main.py`: FastAPI application and all existing API routes.
- `index.html`: Existing Arabic web interface.
- `requirements.txt`: Python runtime dependencies.
- `.python-version`: Pins the Vercel Python runtime to 3.12.
- `vercel.json`: Includes `index.html` in the `main.py` function bundle and sets a 60-second function limit.

## Deploy

1. Upload this folder to a GitHub repository.
2. In Vercel, choose **Add New → Project** and import that repository.
3. Keep the project root at the repository root. Do not set a custom Output Directory.
4. Deploy. Vercel detects the FastAPI `app` object in `main.py` and installs `requirements.txt`.
5. Test `/` and the existing POST endpoints:
   - `/api/login`
   - `/api/token`
   - `/api/bio`
   - `/api/friend`
   - `/api/name`

The browser uses relative paths, so the existing `/api/...` requests remain on the same domain.

## Local run

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows:
# .venv\\Scripts\\activate

pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000`.

## Important operational notes

- Vercel runs requests as serverless functions; it does not keep a permanent Python process running.
- The current application stores the friends list in browser `localStorage` and the JWT in `sessionStorage`; those remain browser-side as in the original.
- External Free Fire/JWT/Info services must remain reachable from Vercel and may change independently.
- The supplied Python source uses `verify=False` for outbound HTTPS requests. This disables TLS certificate verification. It was deliberately left unchanged to preserve the original request behavior, but it is a security risk when transmitting account credentials. Consider enabling certificate verification before using real accounts.
- Deployment packaging and syntax can be checked locally, but successful live login/bio/friend operations depend on the third-party services and cannot be guaranteed without deploying and testing with valid accounts.
