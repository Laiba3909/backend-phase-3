"""
Minimal test server to debug CORS issues
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()

# Minimal CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Test server running"}

@app.post("/api/auth/register")
async def register(user: dict):
    print(f"Received registration: {user}")
    return {
        "access_token": "test-jwt-token",
        "token_type": "bearer",
        "user": {
            "id": "test-id",
            "email": user.get("email"),
            "name": user.get("name"),
            "created_at": "2024-01-01T00:00:00Z",
            "is_active": True
        }
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)