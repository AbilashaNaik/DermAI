
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError
from pwdlib import PasswordHash
from datetime import datetime, timedelta, timezone
from jwt.exceptions import InvalidTokenError
from database import init_db, get_connection
from ml.preprocessing import process_image

import sqlite3
import io
import uuid
import os
import jwt
import json

import torch
import torch.nn as nn
from torchvision import models, transforms


# --------------------------------------------------
# APP CONFIGURATION
# --------------------------------------------------

app = FastAPI(
    title="DermAI Backend API",
    version="0.7.0"
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# --------------------------------------------------
# ENVIRONMENT CONFIGURATION
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent

UPLOAD_DIR = Path(
    os.getenv("DERMAI_UPLOAD_DIR", str(PROJECT_DIR / "uploads"))
).resolve()

PROCESSED_DIR = PROJECT_DIR / "processed"

MODEL_DIR = PROJECT_DIR / "models"
MODEL_PATH = MODEL_DIR / "dermai_mobilenetv3.pth"
CLASS_NAMES_PATH = MODEL_DIR / "class_names.json"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 5 * 1024 * 1024

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError(
        "Set a SECRET_KEY environment variable with at least 32 characters."
    )

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

password_hash = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


# --------------------------------------------------
# AI MODEL CONFIGURATION
# --------------------------------------------------

MODEL_VERSION = "MobileNetV3-Large"

device = torch.device("cpu")

prediction_model = None
class_names = []
model_load_error = None

inference_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


def load_prediction_model():

    global prediction_model
    global class_names
    global model_load_error

    try:

        if not MODEL_PATH.is_file():
            raise FileNotFoundError(
                f"Trained model not found: {MODEL_PATH}"
            )

        if not CLASS_NAMES_PATH.is_file():
            raise FileNotFoundError(
                f"Class names file not found: {CLASS_NAMES_PATH}"
            )

        with CLASS_NAMES_PATH.open(
            "r",
            encoding="utf-8"
        ) as file:
            class_names = json.load(file)

        if not isinstance(class_names, list) or not class_names:
            raise ValueError("Invalid class names file.")

        checkpoint = torch.load(
            MODEL_PATH,
            map_location=device,
            weights_only=True
        )

        checkpoint_classes = checkpoint.get("classes")

        if checkpoint_classes and checkpoint_classes != class_names:
            raise ValueError(
                "Class names do not match the trained model checkpoint."
            )

        model = models.mobilenet_v3_large(weights=None)

        model.classifier[3] = nn.Linear(
            model.classifier[3].in_features,
            len(class_names)
        )

        model.load_state_dict(
            checkpoint["model_state_dict"]
        )

        model.to(device)
        model.eval()

        prediction_model = model
        model_load_error = None

        print("\nDermAI AI model loaded successfully.")
        print(f"Architecture: {MODEL_VERSION}")
        print(f"Classes: {class_names}")

    except Exception as error:

        prediction_model = None
        model_load_error = str(error)

        print("\nWARNING: AI model could not be loaded.")
        print(f"Reason: {error}")


def predict_skin_image(image_path):

    if prediction_model is None:
        raise RuntimeError(
            "AI model is not available. Check model files and backend logs."
        )

    with Image.open(image_path) as image:

        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        input_tensor = inference_transform(image)
        input_tensor = input_tensor.unsqueeze(0).to(device)

    with torch.inference_mode():

        outputs = prediction_model(input_tensor)

        probabilities = torch.softmax(
            outputs,
            dim=1
        )[0]

        predicted_index = int(
            torch.argmax(probabilities).item()
        )

        predicted_label = class_names[predicted_index]

        confidence = float(
            probabilities[predicted_index].item()
        )

    return {
        "predicted_label": predicted_label,
        "confidence": confidence,
        "model_version": MODEL_VERSION,
        "status": "completed"
    }


# --------------------------------------------------
# REQUEST MODEL
# --------------------------------------------------

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)


# --------------------------------------------------
# STARTUP
# --------------------------------------------------

@app.on_event("startup")
def startup():

    init_db()
    load_prediction_model()


# --------------------------------------------------
# AUTHENTICATION HELPERS
# --------------------------------------------------

def create_access_token(user_id: str):

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": user_id,
        "exp": expire
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_user(token: str = Depends(oauth2_scheme)):

    credentials_error = HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")

        if not user_id:
            raise credentials_error

    except InvalidTokenError:
        raise credentials_error

    connection = get_connection()

    try:

        user = connection.execute(
            """
            SELECT user_id, name, email, role
            FROM users
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()

        if user is None:
            raise credentials_error

        return dict(user)

    finally:
        connection.close()


# --------------------------------------------------
# CASE AUTHORIZATION
# --------------------------------------------------

def check_case_access(case_id: str, user: dict):

    connection = get_connection()

    try:

        case = connection.execute(
            "SELECT * FROM cases WHERE case_id = ?",
            (case_id,)
        ).fetchone()

        if case is None:
            raise HTTPException(
                status_code=404,
                detail="Case not found"
            )

        if (
            user["role"] != "admin"
            and case["owner_id"] != user["user_id"]
        ):
            raise HTTPException(
                status_code=403,
                detail="You are not allowed to access this case"
            )

        return dict(case)

    finally:
        connection.close()


# --------------------------------------------------
# HOME API
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "project": "DermAI",
        "message": "Backend is running"
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "model_loaded": prediction_model is not None,
        "model_version": MODEL_VERSION
    }


# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

@app.post("/auth/register", status_code=201)
def register_user(data: RegisterRequest):

    email = data.email.strip().lower()
    name = data.name.strip()

    if not name or "@" not in email:
        raise HTTPException(
            status_code=400,
            detail="Enter a valid name and email"
        )

    user_id = str(uuid.uuid4())
    hashed_password = password_hash.hash(data.password)

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO users (
                user_id,
                name,
                email,
                password_hash,
                role
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                name,
                email,
                hashed_password,
                "user"
            )
        )

        connection.commit()

        return {
            "message": "User registered successfully",
            "user_id": user_id,
            "name": name,
            "email": email,
            "role": "user"
        }

    except sqlite3.IntegrityError:

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    finally:
        connection.close()


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

@app.post("/auth/login")
def login_user(form: OAuth2PasswordRequestForm = Depends()):

    email = form.username.strip().lower()

    connection = get_connection()

    try:

        user = connection.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        if (
            user is None
            or not user["password_hash"]
            or not password_hash.verify(
                form.password,
                user["password_hash"]
            )
        ):
            raise HTTPException(
                status_code=401,
                detail="Incorrect email or password"
            )

        token = create_access_token(user["user_id"])

        return {
            "access_token": token,
            "token_type": "bearer",
            "user_id": user["user_id"],
            "name": user["name"],
            "role": user["role"]
        }

    finally:
        connection.close()


# --------------------------------------------------
# IMAGE UPLOAD AND PREDICTION API
# --------------------------------------------------

@app.post("/upload", status_code=201)
async def upload_image(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty file"
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum size is 5 MB"
        )

    try:

        with Image.open(io.BytesIO(content)) as image:

            image_format = image.format
            width, height = image.size
            image.verify()

    except (UnidentifiedImageError, OSError, ValueError):

        raise HTTPException(
            status_code=400,
            detail="Invalid image"
        )

    extensions = {
        "JPEG": ".jpg",
        "PNG": ".png"
    }

    if image_format not in extensions:

        raise HTTPException(
            status_code=400,
            detail="Only JPG and PNG are supported"
        )

    if width < 32 or height < 32:

        raise HTTPException(
            status_code=400,
            detail="Image must be at least 32x32"
        )

    image_id = str(uuid.uuid4())
    case_id = str(uuid.uuid4())

    saved_name = image_id + extensions[image_format]
    file_path = UPLOAD_DIR / saved_name

    try:

        file_path.write_bytes(content)

    except OSError:

        raise HTTPException(
            status_code=500,
            detail="Could not store uploaded image"
        )

    connection = None

    try:

        connection = get_connection()

        connection.execute(
            """
            INSERT INTO cases (
                case_id,
                owner_id,
                status
            )
            VALUES (?, ?, ?)
            """,
            (
                case_id,
                current_user["user_id"],
                "uploaded"
            )
        )

        connection.execute(
            """
            INSERT INTO uploaded_images (
                image_id,
                case_id,
                original_filename,
                stored_filename,
                content_type,
                file_size,
                width,
                height
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                image_id,
                case_id,
                file.filename or "unknown",
                saved_name,
                file.content_type,
                len(content),
                width,
                height
            )
        )

        connection.commit()

    except sqlite3.Error:

        if connection is not None:
            connection.rollback()

        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Could not save image record to database"
        )

    finally:

        if connection is not None:
            connection.close()

    # PREPROCESSING

    preprocessing_status = "failed"
    preprocessing_details = None

    output_dir = PROCESSED_DIR / case_id / image_id

    try:

        result = process_image(
            file_path,
            output_dir=output_dir
        )

        processed_id = str(uuid.uuid4())

        processed_filename = str(
            Path(result["processed_image_path"]).relative_to(PROJECT_DIR)
        )

        normalized_filename = str(
            Path(result["normalized_array_path"]).relative_to(PROJECT_DIR)
        )

        report_filename = str(
            Path(result["report_path"]).relative_to(PROJECT_DIR)
        )

        connection = get_connection()

        try:

            connection.execute(
                """
                INSERT INTO processed_images (
                    processed_id,
                    case_id,
                    image_id,
                    processed_filename,
                    normalized_array_filename,
                    report_filename,
                    width,
                    height,
                    channels,
                    preprocessing_version,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    processed_id,
                    case_id,
                    image_id,
                    processed_filename,
                    normalized_filename,
                    report_filename,
                    result["width"],
                    result["height"],
                    result["channels"],
                    result["preprocessing_version"],
                    "completed"
                )
            )

            connection.commit()

            preprocessing_status = "completed"

            preprocessing_details = {
                "processed_id": processed_id,
                "dimensions": {
                    "width": result["width"],
                    "height": result["height"]
                },
                "channels": result["channels"],
                "version": result["preprocessing_version"]
            }

        finally:
            connection.close()

    except Exception as error:

        print(f"Preprocessing failed: {error}")

    # AI PREDICTION

    prediction_id = str(uuid.uuid4())

    prediction_result = {
        "prediction_id": prediction_id,
        "predicted_label": None,
        "confidence": None,
        "confidence_percent": None,
        "model_version": MODEL_VERSION,
        "status": "failed",
        "message": "Prediction could not be generated."
    }

    try:

        result = predict_skin_image(file_path)

        prediction_result = {
            "prediction_id": prediction_id,
            "predicted_label": result["predicted_label"],
            "confidence": result["confidence"],
            "confidence_percent": round(
                result["confidence"] * 100,
                2
            ),
            "model_version": result["model_version"],
            "status": "completed",
            "message": (
                "Model prediction generated successfully. "
                "This result is for educational purposes only."
            )
        }

    except Exception as error:

        print(f"AI prediction failed: {error}")

        prediction_result["message"] = (
            "AI prediction unavailable. Check model loading and backend logs."
        )

    # SAVE PREDICTION

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO prediction_history (
                prediction_id,
                case_id,
                image_id,
                predicted_label,
                confidence,
                model_version,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                prediction_id,
                case_id,
                image_id,
                prediction_result["predicted_label"],
                prediction_result["confidence"],
                MODEL_VERSION,
                prediction_result["status"]
            )
        )

        connection.commit()

    except sqlite3.Error as error:

        connection.rollback()

        print(f"Prediction database save failed: {error}")

        prediction_result["database_status"] = "failed"

    else:

        prediction_result["database_status"] = "saved"

    finally:
        connection.close()

    return {
        "message": "Image uploaded and recorded successfully",
        "case_id": case_id,
        "image_id": image_id,
        "filename": file.filename,
        "dimensions": {
            "width": width,
            "height": height
        },
        "status": "uploaded",
        "preprocessing_status": preprocessing_status,
        "preprocessing": preprocessing_details,
        "prediction": prediction_result
    }


# --------------------------------------------------
# USER UPLOAD HISTORY API
# --------------------------------------------------

@app.get("/history")
def get_upload_history(
    current_user: dict = Depends(get_current_user)
):

    connection = get_connection()

    try:

        history = connection.execute(
            """
            SELECT
                cases.case_id,
                uploaded_images.image_id,
                uploaded_images.original_filename AS filename,
                uploaded_images.width,
                uploaded_images.height,
                cases.status,
                cases.created_at,
                prediction_history.predicted_label,
                prediction_history.confidence,
                prediction_history.model_version,
                prediction_history.status AS prediction_status
            FROM cases
            INNER JOIN uploaded_images
                ON cases.case_id = uploaded_images.case_id
            LEFT JOIN prediction_history
                ON uploaded_images.image_id = prediction_history.image_id
            WHERE cases.owner_id = ?
            ORDER BY cases.created_at DESC
            """,
            (current_user["user_id"],)
        ).fetchall()

        return {
            "history": [dict(item) for item in history]
        }

    finally:
        connection.close()


# --------------------------------------------------
# CASE RETRIEVAL API
# --------------------------------------------------

@app.get("/cases/{case_id}")
def get_case(
    case_id: str,
    current_user: dict = Depends(get_current_user)
):

    check_case_access(case_id, current_user)

    connection = get_connection()

    try:

        case = connection.execute(
            "SELECT * FROM cases WHERE case_id = ?",
            (case_id,)
        ).fetchone()

        images = connection.execute(
            """
            SELECT
                image_id,
                original_filename,
                stored_filename,
                content_type,
                file_size,
                width,
                height,
                created_at
            FROM uploaded_images
            WHERE case_id = ?
            """,
            (case_id,)
        ).fetchall()

        return {
            "case": dict(case),
            "images": [dict(image) for image in images]
        }

    finally:
        connection.close()


# --------------------------------------------------
# PROCESSED IMAGE DETAILS API
# --------------------------------------------------

@app.get("/cases/{case_id}/processed-images")
def get_processed_images(
    case_id: str,
    current_user: dict = Depends(get_current_user)
):

    check_case_access(case_id, current_user)

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT *
            FROM processed_images
            WHERE case_id = ?
            ORDER BY created_at DESC
            """,
            (case_id,)
        ).fetchall()

        return {
            "case_id": case_id,
            "processed_images": [dict(row) for row in rows]
        }

    finally:
        connection.close()


# --------------------------------------------------
# PREDICTION HISTORY API
# --------------------------------------------------

@app.get("/cases/{case_id}/predictions")
def get_prediction_history(
    case_id: str,
    current_user: dict = Depends(get_current_user)
):

    check_case_access(case_id, current_user)

    connection = get_connection()

    try:

        predictions = connection.execute(
            """
            SELECT
                prediction_id,
                image_id,
                predicted_label,
                confidence,
                model_version,
                status,
                created_at
            FROM prediction_history
            WHERE case_id = ?
            ORDER BY created_at DESC
            """,
            (case_id,)
        ).fetchall()

        return {
            "case_id": case_id,
            "predictions": [dict(item) for item in predictions]
        }

    finally:
        connection.close()


# --------------------------------------------------
# PROJECT INFORMATION
# --------------------------------------------------

@app.get("/about")
def about():

    return {
        "project": "DermAI",

        "implemented": [
            "Health check",
            "Image validation",
            "Original image storage",
            "SQLite case records",
            "Image metadata storage",
            "Image preprocessing",
            "EXIF orientation correction",
            "RGB conversion",
            "224x224 resizing",
            "Image normalization",
            "Image quality assessment",
            "Processed image storage",
            "Preprocessing metadata storage",
            "MobileNetV3-Large model integration",
            "AI image prediction",
            "Prediction confidence calculation",
            "Prediction history storage",
            "Case retrieval API",
            "Processed image retrieval API",
            "Prediction history API",
            "User upload history API",
            "Prediction details in upload history",
            "User registration",
            "Secure password hashing",
            "JWT login authentication",
            "Case ownership authorization"
        ],

        "pending": [
            "Clinical validation",
            "Quality threshold calibration",
            "Model performance improvement"
        ]
    }
