import os
import uuid
import shutil
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from sqlalchemy.orm import Session

import json
import ast
from langchain_core.messages import ToolMessage

from backend.agent.graph import agent
from backend.db.database import get_db
from backend.db.models import Subject, Deadline

load_dotenv()

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="CampusAI API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request / Response Models
class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default"


class ChatResponse(BaseModel):
    response: str
    thread_id: str

# Health Check
@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "CampusAI API"
    }

# Upload Syllabus
def extract_parsed_data_from_messages(messages) -> dict | None:
    for msg in reversed(messages):
        if isinstance(msg, ToolMessage) or msg.__class__.__name__ == "ToolMessage":
            tool_name = getattr(msg, "name", None)
            # Check if this tool message is from the syllabus parser tool
            if tool_name in ("parse_syllabus", "campusai_parse_syllabus"):
                content = msg.content
                if not content:
                    continue
                
                # Try to parse the content which may be a string, list, or dict
                blocks = None
                if isinstance(content, list):
                    blocks = content
                elif isinstance(content, dict):
                    blocks = [content]
                elif isinstance(content, str):
                    content_str = content.strip()
                    try:
                        blocks = json.loads(content_str)
                    except Exception:
                        try:
                            blocks = ast.literal_eval(content_str)
                        except Exception:
                            blocks = None

                if isinstance(blocks, list):
                    for block in blocks:
                        if isinstance(block, dict):
                            if "text" in block:
                                try:
                                    inner_data = json.loads(block["text"])
                                    if isinstance(inner_data, dict):
                                        return inner_data
                                except Exception:
                                    pass
                            elif "status" in block:
                                return block
                elif isinstance(blocks, dict):
                    if "status" in blocks:
                        return blocks
    return None


@app.post("/api/syllabus/upload")
async def upload_syllabus(file: UploadFile = File(...)):

    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are accepted."
        )

    unique_name = f"{uuid.uuid4()}_{file.filename}"
    save_path = UPLOAD_DIR / unique_name

    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    message = (
        f"Please parse this syllabus PDF and save all deadlines: "
        f"{save_path.resolve()}"
    )

    config = {
        "configurable": {
            "thread_id": "upload"
        }
    }

    try:
        result = await agent.ainvoke(
            {"messages": [("user", message)]},
            config=config,
        )

        last_message = result["messages"][-1]

        response_text = (
            last_message.content
            if hasattr(last_message, "content")
            else str(last_message)
        )

        parsed_data = extract_parsed_data_from_messages(result["messages"])

        response_data = {
            "status": "success",
            "file_saved": str(save_path.resolve()),
            "agent_response": response_text,
        }

        if parsed_data and parsed_data.get("status") == "invalid_syllabus":
            raise HTTPException(
                status_code=400,
                detail="upload a valid syllabus curriculum document"
            )

        if parsed_data and parsed_data.get("status") == "success":
            response_data.update({
                "subject_name": parsed_data.get("subject_name"),
                "subject_code": parsed_data.get("subject_code"),
                "credits": parsed_data.get("credits"),
                "deadlines_saved": parsed_data.get("deadlines_saved", 0),
                "deadlines": parsed_data.get("data", {}).get("deadlines", [])
            })
        else:
            response_data.update({
                "subject_name": "Unknown Subject",
                "subject_code": None,
                "credits": None,
                "deadlines_saved": 0,
                "deadlines": []
            })

        return response_data

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {e}"
        )

# Subjects & Deadlines
@app.get("/api/subjects")
def get_subjects(db: Session = Depends(get_db)):
    subjects = db.query(Subject).order_by(Subject.created_at.desc()).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "code": s.code,
            "credits": s.credits,
            "created_at": s.created_at.isoformat() if s.created_at else None
        }
        for s in subjects
    ]


@app.get("/api/deadlines")
def get_deadlines(db: Session = Depends(get_db)):
    deadlines = db.query(Deadline).join(Subject).order_by(Deadline.deadline_date.asc()).all()
    return [
        {
            "id": d.id,
            "subject_id": d.subject_id,
            "subject_name": d.subject.name,
            "subject_code": d.subject.code,
            "title": d.title,
            "deadline_date": d.deadline_date.isoformat() if d.deadline_date else None,
            "type": d.type,
            "status": d.status,
            "created_at": d.created_at.isoformat() if d.created_at else None
        }
        for d in deadlines
    ]

# Chat
@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    config = {
        "configurable": {
            "thread_id": request.thread_id
        }
    }

    try:

        # ✅ CHANGED
        result = await agent.ainvoke(
            {"messages": [("user", request.message)]},
            config=config,
        )

        last_message = result["messages"][-1]

        response_text = (
            last_message.content
            if hasattr(last_message, "content")
            else str(last_message)
        )

        return ChatResponse(
            response=response_text,
            thread_id=request.thread_id,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {e}"
        )

# Streaming Chat
@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):

    config = {
        "configurable": {
            "thread_id": request.thread_id
        }
    }

    async def token_generator() -> AsyncGenerator[str, None]:

        try:

            async for event in agent.astream_events(
                {"messages": [("user", request.message)]},
                config=config,
                version="v2",
            ):

                if event.get("event") == "on_chat_model_stream":

                    chunk = event.get("data", {}).get("chunk")

                    if chunk and getattr(chunk, "content", None):
                        yield f"data: {chunk.content}\n\n"

            yield "data: [DONE]\n\n"

        except Exception as e:
            yield f"data: [ERROR] {e}\n\n"

    return StreamingResponse(
        token_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# --------------------------------------------------------------------
# Main
# --------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )