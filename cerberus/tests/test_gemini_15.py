import os
from google import genai
from app.core.config import settings

client = genai.Client(api_key=settings.GEMINI_API_KEY)
try:
    response = client.models.generate_content(
        model='gemini-1.5-flash',
        contents='What is 2+2?'
    )
    print("SUCCESS 1.5-flash:", response.text)
except Exception as e:
    print("FAILED 1.5-flash:", e)

try:
    response = client.models.generate_content(
        model='gemini-2.0-flash',
        contents='What is 2+2?'
    )
    print("SUCCESS 2.0-flash:", response.text)
except Exception as e:
    print("FAILED 2.0-flash:", e)
