# # backend/server.py
# import os
# import json
# import logging
# import uuid
# from datetime import datetime, timezone
# from pathlib import Path
# from typing import List, Literal, Optional

# from dotenv import load_dotenv
# from fastapi import FastAPI, APIRouter, HTTPException
# from pydantic import BaseModel, Field, ConfigDict
# from starlette.middleware.cors import CORSMiddleware
# from motor.motor_asyncio import AsyncIOMotorClient
# from groq import Groq

# # -------------------------
# # Load environment
# # -------------------------
# ROOT_DIR = Path(__file__).parent
# load_dotenv(ROOT_DIR / ".env")

# MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
# DB_NAME = os.getenv("DB_NAME", "inkwell_db")
# CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000")
# GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# if not GROQ_API_KEY:
#     raise RuntimeError("GROQ_API_KEY missing in backend/.env")

# # -------------------------
# # Logging
# # -------------------------
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
# )
# logger = logging.getLogger("inkwell-backend")

# # -------------------------
# # MongoDB
# # -------------------------
# client = AsyncIOMotorClient(MONGO_URL)
# db = client[DB_NAME]

# # -------------------------
# # Groq client
# # -------------------------
# groq_client = Groq(api_key=GROQ_API_KEY)

# # -------------------------
# # FastAPI app + router
# # -------------------------
# app = FastAPI(title="Inkwell AI Backend", version="1.0.0")
# api_router = APIRouter(prefix="/api")


# # -------------------------
# # Pydantic models
# # -------------------------
# class StatusCheck(BaseModel):
#     model_config = ConfigDict(extra="ignore")
#     id: str = Field(default_factory=lambda: str(uuid.uuid4()))
#     client_name: str
#     timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# class StatusCheckCreate(BaseModel):
#     client_name: str


# ContentType = Literal["story", "speech", "article", "overview", "marketing"]


# class GenerateRequest(BaseModel):
#     topic: str
#     content_type: ContentType
#     tone: Optional[str] = "neutral"
#     length: Optional[str] = "medium"
#     audience: Optional[str] = "general"
#     language: Optional[str] = "English"


# class ContentSection(BaseModel):
#     heading: str
#     content: str


# class GeneratedContent(BaseModel):
#     model_config = ConfigDict(extra="ignore")
#     id: str
#     topic: str
#     content_type: ContentType
#     sections: List[ContentSection]
#     raw_text: str
#     created_at: datetime
#     tone: Optional[str] = None
#     length: Optional[str] = None
#     audience: Optional[str] = None
#     language: Optional[str] = None


# # -------------------------
# # Prompt builder + parser
# # -------------------------
# def build_prompt(req: GenerateRequest) -> str:
#     type_map = {
#         "story": "a narrative story with a clear beginning, middle, and end",
#         "speech": "a speech suitable for live delivery",
#         "article": "an informative article or blog post",
#         "overview": "a concise high-level overview",
#         "marketing": "a short marketing copy for campaigns/landing pages",
#     }

#     expl = type_map.get(req.content_type, "an article")
#     return f"""
# You are Inkwell AI: generate well-structured writing for a student.

# Write {expl} on the topic: "{req.topic}"

# Audience: {req.audience}
# Tone: {req.tone}
# Desired length: {req.length}
# Language: {req.language}

# **IMPORTANT: ONLY return valid JSON matching the schema below (no markdown / no extra text).**

# {{
#   "title": "string - concise title",
#   "sections": [
#     {{ "heading": "INTRODUCTION", "content": "1-2 paragraphs" }},
#     {{ "heading": "BODY", "content": "2-4 paragraphs with key points and examples" }},
#     {{ "heading": "CONCLUSION", "content": "1-2 paragraphs summarising key ideas" }}
#   ],
#   "word_count": 123
# }}
# """.strip()


# def parse_llm_response(raw_text: str, req: GenerateRequest) -> GeneratedContent:
#     created_at = datetime.now(timezone.utc)
#     content_id = str(uuid.uuid4())

#     # Try JSON parse and map sections -> ContentSection. Fallback to full text.
#     try:
#         payload = json.loads(raw_text)
#         sections_payload = payload.get("sections", [])
#         sections = []
#         for s in sections_payload:
#             heading = str(s.get("heading", "SECTION")).upper()
#             content = str(s.get("content", ""))
#             sections.append(ContentSection(heading=heading, content=content))

#         if not sections:
#             # If the JSON didn't include sections, fallback to single full-text section
#             raise ValueError("No sections parsed from JSON")
#     except Exception:
#         sections = [ContentSection(heading="FULL_TEXT", content=raw_text)]

#     return GeneratedContent(
#         id=content_id,
#         topic=req.topic,
#         content_type=req.content_type,
#         sections=sections,
#         raw_text=raw_text,
#         created_at=created_at,
#         tone=req.tone,
#         length=req.length,
#         audience=req.audience,
#         language=req.language,
#     )


# # -------------------------
# # Routes
# # -------------------------
# @api_router.get("/")
# async def root():
#     return {"message": "Inkwell AI backend running"}


# @api_router.post("/status", response_model=StatusCheck)
# async def create_status_check(input: StatusCheckCreate):
#     status = StatusCheck(**input.model_dump())
#     doc = status.model_dump()
#     doc["timestamp"] = doc["timestamp"].isoformat()
#     await db.status_checks.insert_one(doc)
#     return status


# @api_router.get("/status", response_model=List[StatusCheck])
# async def get_status_checks():
#     data = await db.status_checks.find({}, {"_id": 0}).to_list(500)
#     for d in data:
#         if isinstance(d.get("timestamp"), str):
#             try:
#                 d["timestamp"] = datetime.fromisoformat(d["timestamp"])
#             except Exception:
#                 d["timestamp"] = datetime.now(timezone.utc)
#     return data


# @api_router.post("/generate", response_model=GeneratedContent)
# async def generate_content(req: GenerateRequest):
#     prompt = build_prompt(req)
#     try:
#         # Use model from env
#         model_name = os.getenv("GROQ_MODEL", GROQ_MODEL)

#         # Call Groq chat completions (synchronous call as per groq SDK)
#         completion = groq_client.chat.completions.create(
#             model=model_name,
#             messages=[{"role": "system", "content": "You are Inkwell AI, produce valid JSON as requested."},
#                       {"role": "user", "content": prompt}],
#             temperature=0.2,
#             max_tokens=1500,
#         )

#         # Correct way to access returned content (object attributes)
#         # Groq SDK returns objects, not dicts; use attribute access
#         if not getattr(completion, "choices", None):
#             raise RuntimeError("Empty choices in Groq response")

#         # .choices is a list-like; each choice has .message.content
#         llm_text = completion.choices[0].message.content

#         # Defensive checks
#         if not isinstance(llm_text, str) or not llm_text.strip():
#             raise RuntimeError("Groq returned empty text")

#     except Exception as exc:
#         logger.exception("Groq API error")
#         raise HTTPException(status_code=500, detail=f"Groq API error: {str(exc)}")

#     # Parse & persist
#     generated = parse_llm_response(llm_text, req)
#     doc = generated.model_dump()
#     doc.pop("_id", None)   # ⭐ ensure clean
#     doc["created_at"] = doc["created_at"].isoformat()
#     await db.content_generations.insert_one(doc)

#     return generated


# # @api_router.get("/drafts", response_model=List[GeneratedContent])
# # async def list_drafts(limit: int = 10):
# #     if limit <= 0 or limit > 50:
# #         limit = 10
# #     docs = (
# #         await db.content_generations.find({}, {"_id": 0})
# #         .sort("created_at", -1)
# #         .to_list(length=limit)
# #     )
# #     for d in docs:
# #         if isinstance(d.get("created_at"), str):
# #             try:
# #                 d["created_at"] = datetime.fromisoformat(d["created_at"])
# #             except Exception:
# #                 d["created_at"] = datetime.now(timezone.utc)
# #     return [GeneratedContent(**d) for d in docs]

# @api_router.get("/drafts", response_model=List[GeneratedContent])
# async def list_drafts(limit: int = 10):
#     if limit <= 0 or limit > 50:
#         limit = 10

#     # Force remove _id so frontend gets only clean data
#     docs = (
#         await db.content_generations.find({}, {"_id": 0})
#         .sort("created_at", -1)
#         .to_list(limit)
#     )

#     cleaned = []
#     for d in docs:
#         # MongoDB sometimes returns created_at as string → convert to datetime
#         if isinstance(d.get("created_at"), str):
#             try:
#                 d["created_at"] = datetime.fromisoformat(d["created_at"])
#             except:
#                 d["created_at"] = datetime.now(timezone.utc)

#         cleaned.append(GeneratedContent(**d))

#     return cleaned


# @api_router.get("/drafts/{draft_id}", response_model=GeneratedContent)
# async def get_draft(draft_id: str):
#     doc = await db.content_generations.find_one({"id": draft_id}, {"_id": 0})
#     if not doc:
#         raise HTTPException(status_code=404, detail="Draft not found")
#     if isinstance(doc.get("created_at"), str):
#         doc["created_at"] = datetime.fromisoformat(doc["created_at"])
#     return GeneratedContent(**doc)


# # Register router
# app.include_router(api_router)

# # CORS config (read from env)
# origins = [o.strip() for o in CORS_ORIGINS.split(",") if o.strip()]
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=origins or ["http://localhost:3000"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )


# # Shutdown handler
# @app.on_event("shutdown")
# async def shutdown_db():
#     client.close()

# backend/server.py
import os
import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from groq import Groq

# -------------------------
# Load environment
# -------------------------
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "inkwell_db")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY missing in backend/.env")

# -------------------------
# Logging
# -------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("inkwell-backend")

# -------------------------
# MongoDB
# -------------------------
client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

# -------------------------
# Groq client
# -------------------------
groq_client = Groq(api_key=GROQ_API_KEY)

# -------------------------
# FastAPI app + router
# -------------------------
app = FastAPI(title="Inkwell AI Backend", version="1.0.0")
api_router = APIRouter(prefix="/api")


# -------------------------
# Pydantic models
# -------------------------
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StatusCheckCreate(BaseModel):
    client_name: str


ContentType = Literal["story", "speech", "article", "overview", "marketing"]


class GenerateRequest(BaseModel):
    topic: str
    content_type: ContentType
    tone: Optional[str] = "neutral"
    length: Optional[str] = "medium"
    audience: Optional[str] = "general"
    language: Optional[str] = "English"


class ContentSection(BaseModel):
    heading: str
    content: str


class GeneratedContent(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    topic: str
    content_type: ContentType
    sections: List[ContentSection]
    raw_text: str
    created_at: datetime
    tone: Optional[str] = None
    length: Optional[str] = None
    audience: Optional[str] = None
    language: Optional[str] = None


# -------------------------
# Prompt builder + parser
# -------------------------
def build_prompt(req: GenerateRequest) -> str:
    type_map = {
        "story": "a narrative story with a clear beginning, middle, and end",
        "speech": "a speech suitable for live delivery",
        "article": "an informative article or blog post",
        "overview": "a concise high-level overview",
        "marketing": "a short marketing copy for campaigns/landing pages",
    }

    expl = type_map.get(req.content_type, "an article")
    return f"""
You are Inkwell AI: generate well-structured writing for a student.

Write {expl} on the topic: "{req.topic}"

Audience: {req.audience}
Tone: {req.tone}
Desired length: {req.length}
Language: {req.language}

**IMPORTANT: ONLY return valid JSON matching the schema below (no markdown / no extra text).**

{{
  "title": "string - concise title",
  "sections": [
    {{ "heading": "INTRODUCTION", "content": "1-2 paragraphs" }},
    {{ "heading": "BODY", "content": "2-4 paragraphs with key points and examples" }},
    {{ "heading": "CONCLUSION", "content": "1-2 paragraphs summarising key ideas" }}
  ],
  "word_count": 123
}}
""".strip()


def parse_llm_response(raw_text: str, req: GenerateRequest) -> GeneratedContent:
    created_at = datetime.now(timezone.utc)
    content_id = str(uuid.uuid4())

    # Try JSON parse and map sections -> ContentSection. Fallback to full text.
    try:
        payload = json.loads(raw_text)
        sections_payload = payload.get("sections", [])
        sections = []
        for s in sections_payload:
            heading = str(s.get("heading", "SECTION")).upper()
            content = str(s.get("content", ""))
            sections.append(ContentSection(heading=heading, content=content))

        if not sections:
            # If the JSON didn't include sections, fallback to single full-text section
            raise ValueError("No sections parsed from JSON")
    except Exception:
        sections = [ContentSection(heading="FULL_TEXT", content=raw_text)]

    return GeneratedContent(
        id=content_id,
        topic=req.topic,
        content_type=req.content_type,
        sections=sections,
        raw_text=raw_text,
        created_at=created_at,
        tone=req.tone,
        length=req.length,
        audience=req.audience,
        language=req.language,
    )


# -------------------------
# Small helper for calling Groq
# -------------------------
def call_groq_generate(req: GenerateRequest, model_name: Optional[str] = None) -> str:
    model = model_name or os.getenv("GROQ_MODEL", GROQ_MODEL)
    completion = groq_client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are Inkwell AI, produce valid JSON as requested."},
            {"role": "user", "content": build_prompt(req)},
        ],
        temperature=0.2,
        max_tokens=1500,
    )
    if not getattr(completion, "choices", None):
        raise RuntimeError("Empty choices in Groq response")
    return completion.choices[0].message.content


# -------------------------
# Routes
# -------------------------
@api_router.get("/")
async def root():
    return {"message": "Inkwell AI backend running"}


@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status = StatusCheck(**input.model_dump())
    doc = status.model_dump()
    doc["timestamp"] = doc["timestamp"].isoformat()
    await db.status_checks.insert_one(doc)
    return status


@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    data = await db.status_checks.find({}, {"_id": 0}).to_list(500)
    for d in data:
        if isinstance(d.get("timestamp"), str):
            try:
                d["timestamp"] = datetime.fromisoformat(d["timestamp"])
            except Exception:
                d["timestamp"] = datetime.now(timezone.utc)
    return data


@api_router.post("/generate", response_model=GeneratedContent)
async def generate_content(req: GenerateRequest):
    try:
        llm_text = call_groq_generate(req)
        if not isinstance(llm_text, str) or not llm_text.strip():
            raise RuntimeError("Groq returned empty text")
    except Exception as exc:
        logger.exception("Groq API error")
        raise HTTPException(status_code=500, detail=f"Groq API error: {str(exc)}")

    generated = parse_llm_response(llm_text, req)
    doc = generated.model_dump()
    doc.pop("_id", None)   # ⭐ ensure clean
    doc["created_at"] = doc["created_at"].isoformat()
    await db.content_generations.insert_one(doc)

    return generated


@api_router.get("/drafts", response_model=List[GeneratedContent])
async def list_drafts(limit: int = 10):
    if limit <= 0 or limit > 50:
        limit = 10

    # Force remove _id so frontend gets only clean data
    docs = (
        await db.content_generations.find({}, {"_id": 0})
        .sort("created_at", -1)
        .to_list(limit)
    )

    cleaned = []
    for d in docs:
        # MongoDB sometimes returns created_at as string → convert to datetime
        if isinstance(d.get("created_at"), str):
            try:
                d["created_at"] = datetime.fromisoformat(d["created_at"])
            except:
                d["created_at"] = datetime.now(timezone.utc)

        cleaned.append(GeneratedContent(**d))

    return cleaned


@api_router.get("/drafts/{draft_id}", response_model=GeneratedContent)
async def get_draft(draft_id: str):
    doc = await db.content_generations.find_one({"id": draft_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Draft not found")
    if isinstance(doc.get("created_at"), str):
        doc["created_at"] = datetime.fromisoformat(doc["created_at"])
    return GeneratedContent(**doc)


@api_router.delete("/drafts/{draft_id}", response_model=dict)
async def delete_draft(draft_id: str):
    res = await db.content_generations.delete_one({"id": draft_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Draft not found")
    return {"deleted": True, "id": draft_id}


@api_router.put("/drafts/{draft_id}", response_model=GeneratedContent)
async def regenerate_draft(draft_id: str, req: GenerateRequest):
    # ensure the draft exists
    existing = await db.content_generations.find_one({"id": draft_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Draft not found")

    # generate new content using the provided request values
    try:
        llm_text = call_groq_generate(req)
        if not isinstance(llm_text, str) or not llm_text.strip():
            raise RuntimeError("Groq returned empty text")
    except Exception as exc:
        logger.exception("Groq API error (regenerate)")
        raise HTTPException(status_code=500, detail=f"Groq API error: {str(exc)}")

    generated = parse_llm_response(llm_text, req)
    doc = generated.model_dump()
    doc.pop("_id", None)
    doc["created_at"] = doc["created_at"].isoformat()

    # replace fields in DB for that id
    await db.content_generations.update_one({"id": draft_id}, {"$set": doc}, upsert=False)

    return generated


# Register router
app.include_router(api_router)

# CORS config (read from env)
origins = [o.strip() for o in CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Shutdown handler
@app.on_event("shutdown")
async def shutdown_db():
    client.close()
