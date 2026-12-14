# PostureGuard AI

PostureGuard AI is an MVP pediatric posture monitoring system composed of a local computer vision edge pipeline, a FastAPI backend, and a caregiver mobile web app ("Application Mère").
The edge module computes neck, back/kyphosis, and shoulder tilt angles locally in memory without saving or streaming video, sending JSON telemetry and alerts only after 30 continuous seconds of bad posture.
Caregivers can monitor live readings, review silent alerts and historical posture scores, and browse short rehabilitation exercises in a 390px mobile-first French interface.

## Stack

- **AI Edge (`/ai-edge`)**: Python, OpenCV, MediaPipe Pose, NumPy, Requests
- **Backend (`/backend`)**: Python, FastAPI, Uvicorn, Pydantic v2, SQLite, WebSockets (`/ws/live`)
- **Mobile App (`/mobile-app`)**: React 18, Vite, TailwindCSS, Recharts, Lucide-React

## Project Structure

```text
├── ai-edge/       # PosePipeline (6 landmarks + 0.5 visibility gate), AngleCalculator, 30s FSM, webcam & --mock runner
├── backend/       # FastAPI REST API, SQLite storage, daily posture scoring, exercise catalog, WebSocket broadcast
└── mobile-app/    # 390px caregiver UI (Dashboard, Tendances, Exercices, Profil)
```

## How to Run Locally

Open three terminals from the repository root.

### 1. Backend (`http://localhost:8000`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Interactive OpenAPI documentation is available at `http://localhost:8000/docs`.

### 2. AI Edge (`--mock` simulator or webcam)

```powershell
cd ai-edge
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run without a webcam (recommended for quick local testing):

```powershell
python main.py --mock --backend-url http://localhost:8000
```

*(Optional: pass `--speed 3` to run the 30-second posture cycle 3x faster.)*

Or run with a local webcam (press `q` to quit; frames stay in RAM and are never written to disk):

```powershell
python main.py --backend-url http://localhost:8000
```

### 3. Mobile App (`http://localhost:5173`)

```powershell
cd mobile-app
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` and `/ws` directly to `http://localhost:8000`.

> On macOS/Linux, activate virtual environments with `source .venv/bin/activate`.

### Running Tests & Build Verification

```powershell
# AI Edge unit tests
cd ai-edge
pytest -v

# Backend integration tests
cd ..\backend
pytest -v

# Mobile App production build
cd ..\mobile-app
npm run build
```

## Demo Data

On first startup, the backend creates a local SQLite database (`backend/postureguard.db`, gitignored) and seeds it with synthetic data so every screen renders immediately:

- **Trends (`GET /api/trends?period=7d|30d|90d`)**: 90 days of synthetic daily posture totals (`S_d = (1 - B_d / T_d) * 100`), calibrated so the initial 7-day window averages `78/100` (`+5%` vs. the preceding 7 days).
- **Silent Alert Log (`GET /api/dashboard`)**: 5 sample silent alerts with realistic neck, back, and shoulder tilt readings.
- **Exercises (`GET /api/exercises`)**: 5 static pediatric exercises (`Chin Tucks`, `Cat-Cow Stretches`, `Shoulder Rolls`, `Wall Angels`, `Child's Pose`) ranked against recently detected posture issues.
- **Interactive Controls**: Both `ai-edge/main.py --mock` and the **Profil** tab's demo buttons can trigger a live 30-second alert, reset to upright posture, or toggle the high-risk recommendation banner (`score < 50`).

## Limits

- **Not a medical device**: This is a software prototype for demonstration and educational use; thresholds (`< 150°` neck, `< 165°` back, `> 5°` shoulder tilt) are fixed heuristics and have not been clinically validated.
- **2D single-camera estimation**: Angle accuracy in webcam mode depends heavily on camera height, distance, lighting, and viewing angle (side vs. frontal positioning affects projected 2D vectors).
- **No authentication or multi-user support**: The API has open CORS, no login/token layer, and uses a single hardcoded demo caregiver/child profile (`Marie` / `Léo`).
- **Local storage and placeholder directory**: Data is persisted in a single local SQLite file, and the physiotherapist entries shown in the "Trouver un kinésithérapeute" modal are static placeholder examples rather than a live geolocation search.
