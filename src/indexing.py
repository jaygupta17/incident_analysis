from google.genai.types import ThinkingConfig
import uuid
from datetime import datetime
from google import genai
from google.genai.types import ThinkingLevel,MediaResolution,FileData, Part, Content,GenerateContentConfig, VideoMetadata
from dotenv import load_dotenv
import os
load_dotenv()
from src.schemas import Result, ResultStore, DEFAULT_FIELD_LABELS
from src.prompts import PROMPT

client = None

async def init_client():
    global client
    if client is None:
        client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

async def index_yt(yt_url: str, model: str = "models/gemini-3.1-flash-lite-preview", media_resolution: MediaResolution = MediaResolution.MEDIA_RESOLUTION_LOW, video_metadata: VideoMetadata = None, field_labels: dict = None) -> ResultStore:
    await init_client()
    video_part = Part(
        file_data=FileData(file_uri=yt_url),
        **(dict(video_metadata=video_metadata) if video_metadata else {})
    )
    response = await client.aio.models.generate_content(
        model=model,
        contents=Content(
            parts=[
                video_part,
                Part(text=PROMPT)
            ]
        ),
        config=GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=Result.model_json_schema(),
            media_resolution=media_resolution,
            thinking_config=ThinkingConfig(
                include_thoughts=True,
                thinking_level=ThinkingLevel.MEDIUM
            )
        )
    )
    incidents = response.parsed.incidents if isinstance(response.parsed, Result) else response.parsed.get("incidents", [])
    result_store = ResultStore(
        id=str(uuid.uuid4()),
        filename=yt_url.split("v=")[1],
        source="yt",
        google_id=None,
        model=model,
        media_resolution=media_resolution.name,
        metadata=video_metadata.model_dump() if video_metadata else {},
        incidents=incidents,
        field_labels=field_labels or DEFAULT_FIELD_LABELS,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    return result_store

async def index_video(video_path: str, model: str = "models/gemini-3.1-flash-lite-preview", media_resolution: MediaResolution = MediaResolution.MEDIA_RESOLUTION_LOW, video_metadata: VideoMetadata = None, field_labels: dict = None) -> ResultStore:
    await init_client()
    file = await client.aio.files.upload(file=video_path)
    video_part = Part(
        file_data=FileData(file_uri=file.uri),
        **(dict(video_metadata=video_metadata) if video_metadata else {})
    )
    response = await client.aio.models.generate_content(
        model=model,
        contents=Content(
            parts=[
                video_part,
                Part(text=PROMPT)
            ]
        ),
        config=GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=Result.model_json_schema(),
            media_resolution=media_resolution
        )
    )
    incidents = response.parsed.incidents if isinstance(response.parsed, Result) else response.parsed.get("incidents", [])
    result_store = ResultStore(
        id=str(uuid.uuid4()),
        filename=video_path,
        source="video",
        google_id=file.name,
        model=model,
        media_resolution=media_resolution.name,
        metadata=video_metadata.model_dump() if video_metadata else {},
        incidents=incidents,
        field_labels=field_labels or DEFAULT_FIELD_LABELS,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    return result_store