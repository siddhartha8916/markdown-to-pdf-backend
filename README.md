# Backend Setup & Running

## Local Development

### Windows
```batch
run-backend.bat
```

This will:
1. Activate the virtual environment
2. Start uvicorn on **0.0.0.0:8000** (all IPs)
3. Enable auto-reload on file changes

### macOS / Linux
```bash
chmod +x run-backend.sh
./run-backend.sh
```

### Manual (any OS)
```bash
cd backend
source venv/bin/activate  # or: .\venv\Scripts\activate (Windows)
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## Find Your Machine IP

To connect from the frontend on another machine:

### Windows
```powershell
ipconfig
# Look for IPv4 Address (e.g., 192.168.x.x)
```

### macOS / Linux
```bash
ifconfig
# or: hostname -I
```

## Frontend Configuration

### For Local Development
Update `frontend/.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### For Cross-Network (e.g., frontend on different machine)
Replace `192.168.x.x` with your actual IP:
```
NEXT_PUBLIC_API_URL=http://192.168.x.x:8000
```

### For Deployed Backend (Render/Docker)
```
NEXT_PUBLIC_API_URL=https://markdown-forge-backend.onrender.com
```

## Docker

### Local Testing
```bash
docker-compose up --build
# Backend available at http://localhost:8000
# http://0.0.0.0:8000 from other machines
```

### Deploy to Render
Push to GitHub → Render auto-detects Docker and deploys

## API Endpoints

- **PDF Export:** `POST http://0.0.0.0:8000/api/pdf`
- **API Docs:** `http://0.0.0.0:8000/docs`
- **Health Check:** `GET http://0.0.0.0:8000/docs`

## Troubleshooting

**Can't connect from frontend?**
1. Verify backend is running on `0.0.0.0` (not `127.0.0.1`)
2. Check firewall allows port 8000
3. Use your machine's actual IP (not localhost)
4. Check browser console for CORS errors

**CORS error?**
- Backend now allows all origins in development (`*`)
- For production, update `main.py` with specific allowed origins

**Playwright install issues?**
```bash
cd backend
playwright install chromium
```
