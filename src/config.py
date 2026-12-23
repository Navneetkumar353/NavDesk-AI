"""Shared configuration for the HR and IT Helpdesk application."""

import os
from pathlib import Path

from dotenv import load_dotenv


# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
POLICIES_DIR = DATA_DIR / "policies"


# Load environment variables
load_dotenv(BASE_DIR / ".env")


# OpenAI configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL")


# ChromaDB configuration
CHROMA_PATH = BASE_DIR / (os.getenv("CHROMA_PATH") or ".chroma")
CHROMA_COLLECTION = "company_policies"


# Retrieval configuration
TOP_K = 3


# PostgreSQL configuration
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_DB = os.getenv("POSTGRES_DB")
POSTGRES_USER = os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")


# LiveKit configuration
LIVEKIT_URL = os.getenv("LIVEKIT_URL")
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")


# Deepgram configuration
DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")
DEEPGRAM_STT_MODEL = os.getenv("DEEPGRAM_STT_MODEL", "nova-3")
DEEPGRAM_TTS_MODEL = os.getenv(
    "DEEPGRAM_TTS_MODEL",
    "aura-2-jupiter-en",
)


# Voice session configuration
VOICE_MAX_SESSION_SECONDS = int(
    os.getenv("VOICE_MAX_SESSION_SECONDS", "180")
)


# Demo employee identities
EMPLOYEE_IDS = [
    "E101",
    "E102",
    "E103",
    "E104",
    "E105",
    "E106",
    "E107",
    "E108",
    "E109",
    "E110",
]


# LiveKit agent dispatch
AGENT_NAME = "navdesk-ai"

# Time allowed for the initial browser connection
VOICE_TOKEN_TTL_SECONDS = 60

# Monday.com support ticket configuration

MONDAY_API_TOKEN = os.getenv("MONDAY_API_TOKEN")

MONDAY_BOARD_ID = os.getenv("MONDAY_BOARD_ID")

MONDAY_GROUP_ID = os.getenv("MONDAY_GROUP_ID")


MONDAY_COLUMN_IDS = {
    "employee_id": os.getenv("MONDAY_EMPLOYEE_COLUMN_ID"),
    "category": os.getenv("MONDAY_CATEGORY_COLUMN_ID"),
    "priority": os.getenv("MONDAY_PRIORITY_COLUMN_ID"),
    "status": os.getenv("MONDAY_STATUS_COLUMN_ID"),
    "description": os.getenv("MONDAY_DESCRIPTION_COLUMN_ID"),
}