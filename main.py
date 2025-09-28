# main.py
from fastapi import FastAPI, Depends, HTTPException, File, UploadFile, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import asyncio
import json
import csv
import io
from typing import Optional, List
import os
import uuid
from pathlib import Path

from auth import AuthManager, get_current_user
from database import DatabaseManager, User
from chat import ChatManager
from models import *

# Initialize FastAPI app
app = FastAPI(title="AI Chatbot API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize managers
db_manager = DatabaseManager()
auth_manager = AuthManager()
chat_manager = ChatManager()

security = HTTPBearer()

# Create uploads directory
os.makedirs("uploads", exist_ok=True)

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    db_manager.init_db()

# Simulate AI analysis of image with prompt
def simulate_ai_analysis(file_path: str, prompt: str) -> str:
    """Simulate AI analysis of an image with a given prompt"""
    # Extract file extension to determine image type
    file_extension = Path(file_path).suffix.lower()
    
    # Simulate different responses based on prompt keywords and file type
    prompt_lower = prompt.lower()
    
    responses = []
    
    # Add response based on file type
    if file_extension in ['.jpg', '.jpeg']:
        responses.append("This appears to be a JPEG image with good compression.")
    elif file_extension in ['.png']:
        responses.append("This is a PNG image with transparency support.")
    elif file_extension in ['.gif']:
        responses.append("This is a GIF image, possibly animated.")
    else:
        responses.append("This is an image file.")
    
    # Add responses based on prompt content
    if "describe" in prompt_lower:
        responses.append("Based on the visual analysis, I can see various elements and composition in this image.")
    if "color" in prompt_lower:
        responses.append("The color palette appears to have a mix of warm and cool tones.")
    if "object" in prompt_lower:
        responses.append("I can identify several objects and items in the scene.")
    if "text" in prompt_lower:
        responses.append("There may be textual elements visible in the image.")
    if "quality" in prompt_lower:
        responses.append("The image quality appears to be good with adequate resolution.")
    
    # Default response if no keywords match
    if not responses:
        responses.append("This image has been analyzed according to your prompt.")
    
    return " ".join(responses) + f" [Analysis performed with prompt: '{prompt}']"

# Auth endpoints
@app.post("/auth/signup", response_model=AuthResponse)
async def signup(user_data: UserCreate):
    """Register a new user"""
    try:
        user = auth_manager.create_user(user_data.username, user_data.email, user_data.password)
        token = auth_manager.create_token(user.id)
        return AuthResponse(access_token=token, user_id=user.id, username=user.username)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/auth/login", response_model=AuthResponse)
async def login(user_data: UserLogin):
    """Login user"""
    user = auth_manager.authenticate_user(user_data.username, user_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = auth_manager.create_token(user.id)
    return AuthResponse(access_token=token, user_id=user.id, username=user.username)

# Session endpoints
@app.post("/sessions", response_model=SessionResponse)
async def create_session(
    session_data: SessionCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a new chat session"""
    session = chat_manager.create_session(current_user.id, session_data.title)
    return SessionResponse.from_session(session)

@app.get("/sessions", response_model=List[SessionResponse])
async def list_sessions(current_user: User = Depends(get_current_user)):
    """List all sessions for the current user"""
    sessions = chat_manager.get_user_sessions(current_user.id)
    return [SessionResponse.from_session(session) for session in sessions]

@app.get("/sessions/{session_id}", response_model=SessionDetailResponse)
async def get_session(
    session_id: int,
    current_user: User = Depends(get_current_user)
):
    """Get session details with messages"""
    session = chat_manager.get_session(session_id, current_user.id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = chat_manager.get_session_messages(session_id)
    return SessionDetailResponse(
        id=session.id,
        title=session.title,
        created_at=session.created_at,
        messages=[MessageResponse.from_message(msg) for msg in messages]
    )

@app.delete("/sessions/{session_id}")
async def delete_session(
    session_id: int,
    current_user: User = Depends(get_current_user)
):
    """Delete a session"""
    success = chat_manager.delete_session(session_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"message": "Session deleted successfully"}

# Analysis endpoints
@app.post("/bunch_analyze")
async def bunch_analyze(
    title: str = Form(...),
    prompt: str = Form(...),
    files: List[UploadFile] = File(...),
    base_url:str=Form(...),
    current_user: User = Depends(get_current_user)
):
    """Analyze multiple images with the same prompt"""
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    # Create analysis record
    analysis = db_manager.create_analysis(current_user.id, title, prompt)
    
    # Process each file
    for file in files:
        if file.filename and file.content_type and file.content_type.startswith('image/'):
            # Generate unique filename
            file_extension = Path(file.filename).suffix
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            file_path = f"uploads/{unique_filename}"
            
            # Save file
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            # Create URL for file access
            file_url = f"{base_url}/image/{unique_filename}"
            
            # Simulate AI analysis
            ai_response = simulate_ai_analysis(file_path, prompt)
            
            # Save analysis result
            db_manager.add_analysis_result(
                analysis_id=analysis.id,
                file_path=file_path,
                file_url=file_url,
                response=ai_response
            )
    
    return {"message": "Analysis completed successfully", "analysis_id": analysis.id}

@app.get("/list_analyses", response_model=List[AnalysisResponse])
async def list_analyses(current_user: User = Depends(get_current_user)):
    """Get list of all analyses for the current user"""
    analyses = db_manager.get_user_analyses(current_user.id)
    
    # Get results count for each analysis
    analysis_responses = []
    for analysis in analyses:
        results = db_manager.get_analysis_results(analysis.id)
        analysis_responses.append(
            AnalysisResponse.from_analysis(analysis, len(results))
        )
    
    return analysis_responses

@app.get("/get_analysis/{analysis_id}", response_model=AnalysisDetailResponse)
async def get_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user)
):
    """Get detailed analysis with all results"""
    # Verify analysis belongs to user
    analysis = db_manager.get_analysis(analysis_id, current_user.id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    # Get all results for this analysis
    results = db_manager.get_analysis_results(analysis_id)
    
    return AnalysisDetailResponse(
        id=analysis.id,
        title=analysis.title,
        prompt=analysis.prompt,
        created_at=analysis.created_at,
        results=[AnalysisResultResponse.from_result(result) for result in results]
    )

@app.get("/download_analysis/{analysis_id}")
async def download_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user)
):
    """Download analysis results as CSV"""
    # Verify analysis belongs to user
    analysis = db_manager.get_analysis(analysis_id, current_user.id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    # Get all results for this analysis
    results = db_manager.get_analysis_results(analysis_id)
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write headers
    writer.writerow(['File URL', 'Response', 'Created At'])
    
    # Write data
    for result in results:
        writer.writerow([
            result.file_url,
            result.response,
            result.created_at.isoformat()
        ])
    
    # Prepare response
    csv_content = output.getvalue()
    output.close()
    
    # Create filename
    safe_title = "".join(c for c in analysis.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
    filename = f"analysis_{safe_title}_{analysis_id}.csv"
    
    return StreamingResponse(
        io.BytesIO(csv_content.encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

# Image serving endpoint
@app.get("/image/{filename}")
async def get_image(
    filename: str,
    token: str | None = None,
):
    # If no Authorization header, fall back to ?token= query
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized")

    file_path = f"uploads/{filename}"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Image not found")

    return FileResponse(file_path)

@app.post("/chat/{session_id}")
async def send_message(
    session_id: int,
    message_text: str = Form(...),
    files: List[UploadFile] = File(default=[]),
    current_user: User = Depends(get_current_user)
):
    """Send a message and get streaming response"""
    
    # Verify session belongs to user
    session = chat_manager.get_session(session_id, current_user.id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Handle file uploads
    file_paths = []
    file_urls = []
    for file in files:
        if file.filename:
            # Generate unique filename to avoid conflicts
            file_extension = Path(file.filename).suffix
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            file_path = f"uploads/{unique_filename}"
            
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            file_paths.append(file_path)
            # Create URL for frontend to access the image
            file_urls.append(f"/image/{unique_filename}")
    
    # Save user message
    user_message = chat_manager.add_message(
        session_id=session_id,
        content=message_text,
        role="user",
        file_paths=file_paths,
        file_urls=file_urls
    )
    
    # Generate streaming response
    async def generate_response():
        # Simulate AI processing with predefined responses
        responses = [
            "I understand you're asking about ",
            "that. Let me think about this... ",
            "Based on your message, I can see that ",
            "this is an interesting topic. ",
            "Here's what I think: ",
            "The key points to consider are... ",
            "In conclusion, I hope this helps!"
        ]
        
        full_response = ""
        for i, chunk in enumerate(responses):
            # Simulate processing delay
            await asyncio.sleep(0.5)
            full_response += chunk
            
            # Stream the chunk
            yield f"data: {json.dumps({'content': chunk, 'done': False})}\n\n"
        
        # Save AI response to database
        chat_manager.add_message(
            session_id=session_id,
            content=full_response.strip(),
            role="assistant"
        )
        
        # Send completion signal
        yield f"data: {json.dumps({'content': '', 'done': True})}\n\n"
    
    return StreamingResponse(
        generate_response(),
        media_type="text/plain",
        headers={"Content-Type": "text/event-stream"}
    )

# Static HTML page for testing
@app.get("/", response_class=HTMLResponse)
async def get_test_page():
    """Serve the test HTML page"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Drishti GPT</title>
        <meta charset="UTF-8">

    </head>
    <body>
    You were not supposed to be here
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)