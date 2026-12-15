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

### 1. Backend (`http://127.0.0.1:8000`)

> **Security note:** The API has no authentication and must only be bound to localhost (`127.0.0.1`); do not expose it on a public or local network.

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

**macOS / Linux (bash/zsh):**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs`.

### Environment Variables

- `POSTUREGUARD_DB_PATH`: Optional custom path for the SQLite database file (defaults to `backend/postureguard.db`).
- `POSTUREGUARD_ALLOWED_ORIGINS`: Comma-separated list of allowed CORS and WebSocket origins (defaults to `http://localhost:5173,http://127.0.0.1:5173`). Add `http://localhost:4173` if running `npm run preview` so the WebSocket is not rejected. Wildcards (`*`) are ignored.
- `POSTUREGUARD_DEMO=1`: Enables demo simulation endpoints (`/api/demo/simulate-alert`, `/api/demo/reset-good`, `/api/demo/toggle-high-risk`, `/api/demo/exercises-preview`) and the **Profil** tab simulation controls. Off by default.
- `VITE_DEMO_MODE=true` (frontend): Builds a standalone demo app using bundled synthetic data with zero network calls and a `"Mode démo — données fictives"` badge. Off by default (normal mode displays an offline screen when the backend is unreachable).

### 2. AI Edge (`--mock` simulator or webcam)

**Windows (PowerShell):**
```powershell
cd ai-edge
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux (bash/zsh):**
```bash
cd ai-edge
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run without a webcam (recommended for quick local testing):

```bash
python main.py --mock --backend-url http://127.0.0.1:8000
```

*(Optional: pass `--speed 3` to run the 30-second posture cycle 3x faster.)*

Or run with a local webcam (press `q` to quit; frames stay in RAM and are never written to disk):

```bash
python main.py --backend-url http://127.0.0.1:8000
```

### 3. Mobile App (`http://localhost:5173`)

**Windows / macOS / Linux:**
```bash
cd mobile-app
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` and `/ws` directly to `http://localhost:8000`.

### Running Tests & Build Verification

**Windows (PowerShell):**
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

**macOS / Linux (bash/zsh):**
```bash
# AI Edge unit tests
pytest -v ai-edge/tests

# Backend integration tests
pytest -v backend/tests

# Mobile App production build
cd mobile-app && npm run build
```

## Demo Data

On first startup, the backend creates a local SQLite database (`backend/postureguard.db` by default, or `POSTUREGUARD_DB_PATH`, gitignored) and seeds it with synthetic data so every screen renders immediately:

- **Trends (`GET /api/trends?period=7d|30d|90d`)**: 90 days of synthetic daily posture totals (`S_d = (1 - B_d / T_d) * 100`), calibrated so the initial 7-day window averages `78/100` (`+5%` vs. the preceding 7 days).
- **Silent Alert Log (`GET /api/dashboard`)**: 5 sample silent alerts with realistic neck, back, and shoulder tilt readings.
- **Exercises (`GET /api/exercises`)**: 5 static pediatric exercises (`Chin Tucks`, `Cat-Cow Stretches`, `Shoulder Rolls`, `Wall Angels`, `Child's Pose`) ranked against recently detected posture issues.
- **Interactive Controls**: `ai-edge/main.py --mock` drives live posture transitions; setting `POSTUREGUARD_DEMO=1` additionally unlocks the **Profil** tab buttons to trigger a simulated 30-second alert, reset to upright posture, or preview the high-risk banner.

## Tester sur Android

> **Important :** Ce build Android fonctionne exclusivement sur des données fictives embarquées (aucun appel réseau) ; connecter un vrai backend depuis le téléphone nécessite d'abord d'ajouter une authentification car l'API n'en possède aucune.

**Prérequis :** JDK 17 et Android SDK (avec `ANDROID_HOME` configuré).

**Windows (PowerShell) :**
```powershell
cd mobile-app
npm install
$env:VITE_DEMO_MODE="true"
npm run build
npx cap sync android
cd android
$env:ANDROID_HOME="$env:LOCALAPPDATA\Android\Sdk"
.\gradlew.bat assembleDebug
```

**macOS / Linux (bash/zsh) :**
```bash
cd mobile-app
npm install
VITE_DEMO_MODE=true npm run build
npx cap sync android
cd android
./gradlew assembleDebug
```

L'APK généré se trouve dans :
`mobile-app/android/app/build/outputs/apk/debug/app-debug.apk`

**Installation sur téléphone Android :**
- Via USB avec débogage USB activé :
  ```bash
  adb install -r mobile-app/android/app/build/outputs/apk/debug/app-debug.apk
  ```
- Ou en transférant `app-debug.apk` sur le téléphone puis en l'ouvrant (autoriser l'installation depuis des sources inconnues si demandé).

## Limits

- **Not a medical device**: This is a software prototype for demonstration and educational use; thresholds (`< 150°` neck, `< 165°` back, `> 5°` shoulder tilt) are fixed heuristics and have not been clinically validated.
- **2D single-camera estimation**: Angle accuracy in webcam mode depends heavily on camera height, distance, lighting, and viewing angle (side vs. frontal positioning affects projected 2D vectors).
- **No authentication or multi-user support**: CORS (and WebSocket origin checks) are restricted to the local dev origins (`http://localhost:5173` and `http://127.0.0.1:5173`), while the API still has no authentication and must never be exposed beyond localhost; it also uses a single hardcoded demo caregiver/child profile (`Marie` / `Léo`).
- **Local storage and no practitioner directory**: Data is persisted in a single local SQLite file, and the "Consulter un professionnel" modal lists no practitioners and explicitly states that no directory is integrated.
- **Single-sensor concurrency model**: SQLite calls run synchronously inside async FastAPI handlers and `live_state` is an in-memory dictionary without a lock, which is acceptable at roughly one message per second for a single local sensor, but not beyond.
