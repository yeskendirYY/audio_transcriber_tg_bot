import requests

response = requests.post(
    "https://shai.pro/v1/workflows/run",
    headers={
        "Authorization": "Bearer app-ot5vjs1UrNOhf847e51a84vD",
        "Content-Type": "application/json",
    },
    json={
        "inputs": {"transcribe": "Не работает тамофон. Третий подъезд и дверь открыта."},
        "response_mode": "blocking",
        "user": "test",
    },
)

print(response.status_code)
print(response.json())