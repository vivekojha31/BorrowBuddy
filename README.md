# BorrowBuddy

A campus-based peer-to-peer item borrowing platform built with React (Vite + Tailwind CSS), FastAPI, MongoDB Atlas (PyMongo), and Cloudinary.

## Setup

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your MongoDB Atlas URI, JWT secret, and Cloudinary credentials
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`.
