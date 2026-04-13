from google.genai.types import MediaResolution,VideoMetadata
import os
from src.indexing import index_yt, index_video
from src.files import save_json, load_json
from src.schemas import ResultStore, DEFAULT_FIELD_LABELS

async def run(yt_or_path: str, model: str = "models/gemini-3.1-flash-lite-preview", media_resolution: MediaResolution = MediaResolution.MEDIA_RESOLUTION_LOW, video_metadata: VideoMetadata = None, field_labels: dict = None) -> ResultStore:
    if field_labels is None:
        field_labels = DEFAULT_FIELD_LABELS
    if yt_or_path.startswith("https://www.youtube.com/watch?v="):
        response = await index_yt(yt_or_path, model, media_resolution, video_metadata, field_labels)
    else:
        response = await index_video(yt_or_path, model, media_resolution, video_metadata, field_labels)
    await save_json(f"results/{response.id}/result.json", response.model_dump())
    return response

async def get_result(id:str) -> ResultStore:
    return ResultStore(**await load_json(f"results/{id}/result.json"))
    
async def list_results() -> list[ResultStore]:
    results = []
    if not os.path.exists("results"):
        return results
    for id in os.listdir("results"):
        try:
            data = await load_json(f"results/{id}/result.json")
            results.append(ResultStore(**data))
        except Exception:
            continue
    return results