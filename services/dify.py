import os
import aiohttp

async def classify_ticket(text: str, user_id: int) -> str:
    """Отправляет текст в Dify и возвращает тип задачи."""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            os.getenv("DIFY_URL"),
            headers={
                "Authorization": f"Bearer {os.getenv('DIFY_API_KEY')}",
                "Content-Type": "application/json"
            },
            json={
                "inputs": {"transcribe": text},
                "response_mode": "blocking",
                "user": str(user_id),
            },
        ) as response:
            result = await response.json()
            return result["data"]["outputs"]["type_comment"]
        
async def postprocess_text(text: str, user_id: int) -> str:
    """Постобработка текста через LLM — конвертация чисел, причёсывание."""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            os.getenv("DIFY_POSTPROCESS_URL"),
            headers={
                "Authorization": f"Bearer {os.getenv('DIFY_POSTPROCESS_KEY')}",
                "Content-Type": "application/json",
            },
            json={
                "inputs": {"text": text},
                "response_mode": "blocking",
                "user": str(user_id),
            },
        ) as response:
            result = await response.json()
            return result["data"]["outputs"]["processed_text"]