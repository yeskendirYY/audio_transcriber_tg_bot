import aiohttp
import os

async def transcribe_audio(file_path: str) -> str:
    """Отправляет аудиофайл в STT и возвращает текст."""
    async with aiohttp.ClientSession() as session:
        with open(file_path, "rb") as f:
            form = aiohttp.FormData()
            form.add_field("file", f, filename=os.path.basename(file_path))

            async with session.post(os.getenv("STT_URL"), data=form) as response:
                result = await response.json()
                return result.get("text", "")