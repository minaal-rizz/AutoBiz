from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from app.routes import tools
from app.routes.chat import router as chat_router, session_router
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(BASE_DIR, ".env")
load_dotenv(dotenv_path=env_path)

from app.routes import auth, user

app = FastAPI(
    title="Business Automation API System",
    description="Backend API for the Business Automation SaaS Platform",
    version="1.0.0"
)

# Allow CORS for Flutter Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Update this to specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(user.router)
app.include_router(tools.router)
app.include_router(chat_router)
app.include_router(session_router)

import os
# print(f"UVICORN BOOT: SUPABASE_URL is {os.environ.get('SUPABASE_URL')}")
# print("DATABASE FILE -> SUPABASE_URL:", os.getenv("SUPABASE_URL"))
# print("DATABASE FILE -> SUPABASE_KEY:", os.getenv("SUPABASE_KEY"))

@app.get("/")
async def root():
    return {"message": "Welcome to the Business Automation API System"}
