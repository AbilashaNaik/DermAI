# DermAI – API Contract Documentation

## 1. Project Overview
**Project:** DermAI – Skin Disease Detector from Mobile Images Using Deep Learning

**Backend:** FastAPI  
**Authentication:** JWT (JSON Web Token)  
**Database:** SQLite

## 2. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Check backend status |
| GET | `/health` | Health check |
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Login and generate JWT token |
| POST | `/upload` | Upload an image (authentication required) |
| GET | `/cases/{case_id}` | Retrieve case details |
| GET | `/cases/{case_id}/predictions` | Retrieve prediction history |
| GET | `/about` | Get project information |

## 3. Authentication

DermAI uses JWT-based authentication.

- Users register with their details.
- Passwords are stored as secure hashes.
- Users log in using their credentials.
- The backend generates a JWT access token.
- Protected endpoints require a valid Bearer token.

**Authorization Header:**
`Authorization: Bearer <access_token>`

## 4. Access Control

- A user can access their own cases.
- A user cannot access another user's cases.
- Unauthenticated requests are rejected.
- Admin access is controlled through user roles.

## 5. HTTP Status Codes

| Status Code | Meaning |
|---|---|
| 200 | Request successful |
| 201 | Resource created successfully |
| 401 | Authentication required or invalid |
| 403 | Access forbidden |
| 404 | Resource not found |
| 422 | Validation error |

## 6. Security Testing

The following tests were successfully performed:

1. User registration – Successful.
2. User login and JWT generation – Successful.
3. Authenticated image upload – Successful.
4. Case retrieval by owner – Successful.
5. Prediction history retrieval – Successful.
6. Unauthenticated case access – Blocked with 401.
7. Accessing another user's case – Blocked with 403.

## 7. Current Limitation

Prediction history retrieval is implemented, but AI model inference is not yet integrated. Therefore, the prediction history currently returns an empty list when no predictions exist.

## 8. API Testing

Interactive API documentation and endpoint testing are available through:

`http://127.0.0.1:8000/docs`

The local server must be running to access Swagger UI.