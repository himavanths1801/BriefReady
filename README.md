# BriefReady

BriefReady is a web tool for freelancers. I paste a short, vague client request. It returns a draft brief that separates what is confirmed, what is unclear and what is missing. The rules are in `BRIEFREADY.md`.

- `backend/`: Python and FastAPI. More detail in `backend/README.md`.
- `frontend/`: React and Vite.

## Run it on my machine

I need two PowerShell windows. Put my API keys in `backend/.env` first (copy `backend/.env.example`).

Back end, from `backend/`. It runs on port 8001:

```powershell
python -m uvicorn main:app --reload --port 8001
```

Front end, from `frontend/`:

```powershell
npm install
npm run dev
```

Then I open http://localhost:5173 in the browser. I use `localhost`, not `127.0.0.1`, because `localhost:5173` is the address the back end allows (`ALLOWED_ORIGINS`).

The front end finds the back end at `http://127.0.0.1:8001`. To change that, copy `frontend/.env.example` to `frontend/.env` and edit `VITE_API_URL`. The real `.env` files are never committed.

## Run the tests

Front end, from `frontend/`:

```powershell
npm test
```

Back end, from `backend/`:

```powershell
python -m pytest
```

Neither needs a network or a key.

## Build the front end

```powershell
npm run build
```
