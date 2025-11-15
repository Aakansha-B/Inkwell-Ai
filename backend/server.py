from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Literal, Optional
import uuid
from datetime import datetime, timezone
import json

try:
    from emergentintegrations.llm.chat import LlmChat, UserMessage
except Exception:  # pragma: no cover - library may not be installed yet
    LlmChat = None  # type: ignore
    UserMessage = None  # type: ignore


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

# MongoDB connection
mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

# Create the main app without a prefix
app = FastAPI(title="Inkwell AI Backend", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# ---------- Models ----------


class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StatusCheckCreate(BaseModel):
    client_name: str


ContentType = Literal["story", "speech", "article", "overview", "marketing"]


class GenerateRequest(BaseModel):
    """Request body for generating structured content."""

    topic: str
    content_type: ContentType
    tone: Optional[str] = Field(default="neutral")
    length: Optional[str] = Field(default="medium", description="short | medium | long")
    audience: Optional[str] = Field(default="general")
    language: Optional[str] = Field(default="English")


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


# ---------- LLM helper ----------


logger = logging.getLogger(__name__)

_llm_chat: Optional["LlmChat"] = None


def get_llm_chat() -> "LlmChat":
    """Lazily create a shared LLM client using the universal key.

    Raises HTTPException(500) with a clear message if the key or library is missing.
    """

    global _llm_chat

    if _llm_chat is not None:
        return _llm_chat

    if LlmChat is None or UserMessage is None:
        logger.error("emergentintegrations library is not installed.")
        raise HTTPException(
            status_code=500,
            detail=(
                "LLM integrations library is missing. "
                "Ask your mentor to install 'emergentintegrations' in the backend environment."
            ),
        )

    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        logger.error("EMERGENT_LLM_KEY is not set in backend .env")
        raise HTTPException(
            status_code=500,
            detail=(
                "EMERGENT_LLM_KEY is not configured. "
                "Add EMERGENT_LLM_KEY to /app/backend/.env and restart the backend."
            ),
        )

    chat = LlmChat(
        api_key=api_key,
        session_id="inkwell-ai-session",
        system_message=(
            "You are Inkwell AI, an assistant that writes high-quality, structured "
            "content for students. Always respond in valid JSON using the schema "
            "you are given."
        ),
    )

    # Use OpenAI gpt-4o-mini by default (good quality + affordable)
    chat = chat.with_model("openai", "gpt-4o-mini")

    _llm_chat = chat
    return _llm_chat


def build_prompt(req: GenerateRequest) -> str:
    """Create a clear, constrained prompt for the LLM.

    The model is asked to return STRICT JSON matching the schema below.
    """

    type_explainer = {
        "story": "a narrative story with clear beginning, middle, and end",
        "speech": "a speech that could be spoken aloud with rhetorical devices",
        "article": "an informative article or blog-style explanation",
        "overview": "a high-level overview explaining core ideas in simple terms",
        "marketing": "marketing copy that could be used in campaigns or landing pages",
    }[req.content_type]

    return f"""
You are Inkwell AI, helping a student generate structured, high-quality writing.

Write {type_explainer} on the topic: "{req.topic}".

Audience: {req.audience}
Tone: {req.tone}
Desired length: {req.length}
Language: {req.language}

You MUST respond in **valid JSON only** (no markdown, no comments, no backticks).
Use this exact JSON schema:

{{
  "title": "string - clear, concise title",
  "sections": [
    {{ "heading": "INTRODUCTION", "content": "1-2 paragraphs" }},
    {{ "heading": "BODY", "content": "2-4 paragraphs with key points and examples" }},
    {{ "heading": "CONCLUSION", "content": "1-2 paragraphs summarising key ideas" }}
  ],
  "word_count": 123
}}

Rules:
- ONLY return JSON, nothing else.
- Do not include markdown, explanations, or extra keys.
- Keep the language clear and student-friendly.
""".strip()


def parse_llm_response(raw_text: str, req: GenerateRequest) -> GeneratedContent:
    """Convert LLM raw text into our GeneratedContent model.

    Falls back gracefully if JSON parsing fails.
    """

    created_at = datetime.now(timezone.utc)
    content_id = str(uuid.uuid4())

    try:
        data = json.loads(raw_text)
        sections_payload = data.get("sections") or []
        sections: List[ContentSection] = []
        for s in sections_payload:
            try:
                sections.append(
                    ContentSection(
                        heading=str(s.get("heading", "SECTION")).upper(),
                        content=str(s.get("content", "")),
                    )
                )
            except Exception:
                continue

        # Fallback if sections ended up empty
        if not sections:
            sections = [
                ContentSection(
                    heading="FULL_TEXT",
                    content=raw_text,
                )
            ]
    except Exception:
        # Raw text is not JSON – use a single section
        sections = [
            ContentSection(
                heading="FULL_TEXT",
                content=raw_text,
            )
        ]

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


# ---------- Routes ----------


@api_router.get("/")
async def root():
    return {"message": "Inkwell AI backend is running"}


@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)

    # Convert to dict and serialize datetime to ISO string for MongoDB
    doc = status_obj.model_dump()
    doc["timestamp"] = doc["timestamp"].isoformat()

    await db.status_checks.insert_one(doc)
    return status_obj


@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    # Exclude MongoDB's _id field from the query results
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)

    # Convert ISO string timestamps back to datetime objects
    for check in status_checks:
        if isinstance(check.get("timestamp"), str):
            try:
                check["timestamp"] = datetime.fromisoformat(check["timestamp"])
            except ValueError:
                continue

    return status_checks


@api_router.post("/generate", response_model=GeneratedContent)
async def generate_content(req: GenerateRequest):
    """Main endpoint: generate structured content using the LLM.

    This is what the React frontend will call.
    """

    chat = get_llm_chat()

    # Build prompt and call LLM
    user_message = UserMessage(text=build_prompt(req))

    try:
        llm_raw = await chat.send_message(user_message)
    except HTTPException:
        raise
    except Exception as exc:  # pragma: no cover - runtime safety
        logger.exception("Error while calling LLM: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to generate content.")

    # Handle several potential shapes of the response from the integration lib
    if isinstance(llm_raw, str):
        raw_text = llm_raw
    else:
        text_attr = getattr(llm_raw, "text", None)
        raw_text = text_attr if isinstance(text_attr, str) else str(llm_raw)

    generated = parse_llm_response(raw_text, req)

    # Persist to MongoDB as a simple document (ObjectId excluded from responses)
    doc = generated.model_dump()
    doc["created_at"] = doc["created_at"].isoformat()
    await db.content_generations.insert_one(doc)

    return generated


@api_router.get("/drafts", response_model=List[GeneratedContent])
async def list_drafts(limit: int = 10):
    """Return the most recent generated items (simple drafts view)."""

    if limit <= 0 or limit > 50:
        limit = 10

    docs = (
        await db.content_generations
        .find({}, {"_id": 0})
        .sort("created_at", -1)
        .to_list(length=limit)
    )

    for doc in docs:
        if isinstance(doc.get("created_at"), str):
            try:
                doc["created_at"] = datetime.fromisoformat(doc["created_at"])
            except ValueError:
                doc["created_at"] = datetime.now(timezone.utc)

    # Pydantic will coerce dicts into GeneratedContent objects
    return [GeneratedContent(**doc) for doc in docs]


@api_router.get("/drafts/{draft_id}", response_model=GeneratedContent)
async def get_draft(draft_id: str):
    """Fetch a single generated draft by its id."""

    doc = await db.content_generations.find_one({"id": draft_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Draft not found")

    if isinstance(doc.get("created_at"), str):
        try:
            doc["created_at"] = datetime.fromisoformat(doc["created_at"])
        except ValueError:
            doc["created_at"] = datetime.now(timezone.utc)

    return GeneratedContent(**doc)


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger.setLevel(logging.INFO)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
