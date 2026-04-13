import json
import os
import asyncio

def _sync_save_json(path: str, data: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

async def save_json(path: str, data: dict):
    await asyncio.to_thread(_sync_save_json, path, data)

def _sync_load_json(path: str) -> dict:
    with open(path, "r") as f:
        return json.load(f)

async def load_json(path: str) -> dict:
    return await asyncio.to_thread(_sync_load_json, path)