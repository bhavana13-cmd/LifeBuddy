from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os
import urllib.parse
from dotenv import load_dotenv
import httpx
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Import database module
import db
db.init_db()

# Assuming rag.py exists and exports this
from rag import retrieve_context 
from gemini import build_prompt, generate_reply

load_dotenv()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("ALLOWED_ORIGIN", "*")],
    allow_methods=["POST", "GET"],
    allow_headers=["*"]
)

# Authentication Dependency
async def get_current_user_id(authorization: str = Header(None)) -> int:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authentication token")
    token = authorization.split(" ")[1]
    user_id = db.get_user_id_by_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired session token")
    return user_id

# Pydantic Schemas
class Message(BaseModel):
    role: str
    content: str
    time: Optional[str] = None

class QueryRequest(BaseModel):
    message: str
    behavioural_summary: str
    concerns: List[str]
    conversation_history: List[Message]

class RegisterRequest(BaseModel):
    username: str
    password: str
    name: Optional[str] = None

class LoginRequest(BaseModel):
    username: str
    password: str

class ProfileUpdateRequest(BaseModel):
    name: str
    bio: str

class QuizSaveRequest(BaseModel):
    date: str
    type: str
    score: float
    maxScore: float
    label: Optional[str] = None

class OnboardingRequest(BaseModel):
    concerns: List[str]

# --- Auth Routes ---

@app.post("/api/auth/register")
def register(req: RegisterRequest):
    try:
        user_id = db.register_user(req.username, req.password, req.name)
        token = db.create_session(user_id)
        user_state = db.get_user_state(user_id)
        return {"token": token, "user": user_state}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/login")
def login(req: LoginRequest):
    user_id = db.login_user(req.username, req.password)
    if not user_id:
        raise HTTPException(status_code=400, detail="Invalid username or password")
    
    token = db.create_session(user_id)
    user_state = db.get_user_state(user_id)
    return {"token": token, "user": user_state}

# --- User Routes ---

@app.get("/api/user/state")
def get_state(user_id: int = Depends(get_current_user_id)):
    state = db.get_user_state(user_id)
    if not state:
        raise HTTPException(status_code=404, detail="User not found")
    return state

@app.post("/api/user/profile")
def update_profile(req: ProfileUpdateRequest, user_id: int = Depends(get_current_user_id)):
    try:
        return db.update_profile(user_id, req.name, req.bio)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/user/quiz")
def save_quiz(req: QuizSaveRequest, user_id: int = Depends(get_current_user_id)):
    try:
        return db.save_quiz_result(user_id, req.date, req.type, req.score, req.maxScore, req.label)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/user/onboarding")
def save_onboarding(req: OnboardingRequest, user_id: int = Depends(get_current_user_id)):
    try:
        return db.update_concerns(user_id, req.concerns)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Application Routes ---

@app.get("/api/ping")
def ping():
    return {"status": "ok"}

@app.get("/api/youtube-search")
async def youtube_search(q: str):
    youtube_api_key = os.getenv("YOUTUBE_API_KEY")
    if not youtube_api_key:
        raise HTTPException(status_code=500, detail="YOUTUBE_API_KEY not configured on server. Please add it to Secrets.")
    
    url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&maxResults=6&q={urllib.parse.quote(q)}&type=video&key={youtube_api_key}"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=502, detail="Failed to connect to YouTube API")

@app.post("/api/query")
def query(req: QueryRequest, authorization: Optional[str] = Header(None)):
    try:
        user_id = None
        # Check if auth header is present and valid
        if authorization and authorization.startswith("Bearer "):
            token = authorization.split(" ")[1]
            user_id = db.get_user_id_by_token(token)
            
        if user_id:
            # Load user from database and override client-supplied context
            state = db.get_user_state(user_id)
            behavioural_summary = state["behaviouralSummary"]
            concerns = state["concerns"]
            
            # Reformat database messages for the build prompt
            # Only use last 10 messages to avoid prompt bloat
            history = [{"role": m["role"], "content": m["content"]} for m in state["conversationHistory"][-10:]]
            
            # Save user message to database
            db.save_message(user_id, "user", req.message)
        else:
            behavioural_summary = req.behavioural_summary
            concerns = req.concerns
            history = [m.model_dump() for m in req.conversation_history]

        cbt_context = retrieve_context(req.message, concerns)
        
        prompt = build_prompt(
            message=req.message,
            cbt_context=cbt_context,
            behavioural_summary=behavioural_summary,
            conversation_history=history
        )

        result = generate_reply(prompt, concerns)
        
        if user_id:
            # Save assistant response to database
            db.save_message(user_id, "assistant", result["reply"])
            # Update user's behavioural summary and tags
            db.update_behavioural_summary(user_id, result["updatedSummary"], result["suggestedTags"])
            
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# SPA Fallback and Static Files Mount
if os.path.isdir("dist") and os.path.isdir("dist/assets"):
    app.mount("/assets", StaticFiles(directory="dist/assets"), name="assets")

@app.get("/{full_path:path}")
async def catch_all(full_path: str):
    path = os.path.join("dist", full_path)
    
    # Return requested static file if it exists
    if os.path.isfile(path) and full_path != "":
        return FileResponse(path)
        
    # Otherwise return the index.html for client-side routing
    index = os.path.join("dist", "index.html")
    if os.path.isfile(index):
        return FileResponse(index)
        
    return {"message": "CBT Therapy API is running. (No static frontend found in /dist)"}