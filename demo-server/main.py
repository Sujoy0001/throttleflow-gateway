
import time
import uuid
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


# ==================== APP CONFIGURATION ====================

app = FastAPI(
    title="HTTP Methods API",
    description="Demo API with GET, POST, PUT, PATCH, DELETE, CORS and Middleware",
    version="1.0.0"
)


# ==================== CORS MIDDLEWARE ====================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== LOGGING CONFIGURATION ====================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api")


# ==================== REQUEST MIDDLEWARE ====================

@app.middleware("http")
async def request_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start_time = time.perf_counter()

    logger.info(
        f"REQUEST | {request.method} | {request.url.path} | ID: {request_id}"
    )

    try:
        response = await call_next(request)

        process_time = time.perf_counter() - start_time

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = str(round(process_time, 4))

        logger.info(
            f"RESPONSE | {request.method} | {request.url.path} "
            f"| STATUS: {response.status_code} "
            f"| TIME: {process_time:.4f}s"
        )

        return response

    except Exception:
        logger.exception(
            f"ERROR | {request.method} | {request.url.path} | ID: {request_id}"
        )
        raise


# ==================== DATABASE (TEMPORARY) ====================

users = {}
user_id_counter = 1


# ==================== PYDANTIC SCHEMAS ====================

class User(BaseModel):
    name: str
    email: str
    age: int


class UserUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    age: int | None = None


# ==================== GET APIs ====================

@app.get("/")
def home():
    return {
        "message": "FastAPI is running",
        "version": "1.0.0"
    }


@app.get("/users")
def get_users():
    return {
        "total": len(users),
        "users": list(users.values())
    }


# ==================== POST APIs ====================

@app.post("/users", status_code=201)
def create_user(user: User):
    global user_id_counter

    new_user = {
        "id": user_id_counter,
        **user.model_dump(),
        "active": False
    }

    users[user_id_counter] = new_user
    user_id_counter += 1

    return {
        "message": "User created successfully",
        "user": new_user
    }


# ==================== PUT APIs ====================

@app.put("/users/{user_id}/status")
def update_status(user_id: int, active: bool = True):
    if user_id not in users:
        raise HTTPException(status_code=404, detail="User not found")

    users[user_id]["active"] = active

    return {
        "message": "Status updated successfully",
        "user": users[user_id]
    }


# ==================== PATCH APIs ====================

@app.patch("/users/{user_id}/age")
def update_age(user_id: int, age: int):
    if user_id not in users:
        raise HTTPException(status_code=404, detail="User not found")

    users[user_id]["age"] = age

    return {
        "message": "Age updated successfully",
        "user": users[user_id]
    }


# ==================== DELETE APIs ====================

@app.delete("/users/{user_id}")
def delete_user(user_id: int):
    if user_id not in users:
        raise HTTPException(status_code=404, detail="User not found")

    deleted_user = users.pop(user_id)

    return {
        "message": "User deleted successfully",
        "user": deleted_user
    }


@app.delete("/users")
def delete_all_users():
    total_deleted = len(users)
    users.clear()

    return {
        "message": "All users deleted",
        "deleted_count": total_deleted
    }
