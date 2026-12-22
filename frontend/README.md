# DermAI — Skin Image Upload System

## 1. Project Overview

DermAI is an AI-powered skin image analysis application. It provides secure user registration and login, image upload, image validation, and case-based image storage.

**Current scope:** Application foundation, authentication, authorization, and image upload. AI prediction integration is not yet included in this task.

## 2. Technology Stack

### Frontend
- React
- Vite
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- Uvicorn
- SQLite
- PyJWT
- pwdlib with Argon2 password hashing
- Pillow for image validation

## 3. Project Structure

```text
DermAi_W2.3/
│
├── main.py
├── database.py
├── requirements.txt
├── derm ai.db
├── uploads/
├── .gitignore
├── README.md
│
└── frontend/
    ├── package.json
    ├── package-lock.json
    └── src/
        ├── App.jsx
        ├── pages/
        │   └── UploadPage.jsx
        ├── services/
        │   └── api.js
        └── styles/
            └── UploadPage.css
```

## 4. Prerequisites

Install the following:
- Python 3.10 or later
- Node.js and npm
- Visual Studio Code (recommended)

## 5. Backend Setup

Open PowerShell in the project root folder.

### Step 1: Create a virtual environment

```powershell
python -m venv .venv
```

### Step 2: Activate the environment

```powershell
