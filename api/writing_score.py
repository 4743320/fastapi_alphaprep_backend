# from fastapi import APIRouter, HTTPException
# from pydantic import BaseModel
# import requests

# router = APIRouter()

# class EssaySubmission(BaseModel):
#     essay: str

# @router.get("/health")
# def writing_model_health():
#     return {"status": "ok"}

# @router.post("/score_essay")
# def score_essay(submission: EssaySubmission):
#     hf_space_url = "https://hf.space/embed/alphaprep/ielts-engine-2nd-iteration/api/predict"

#     payload = {"data": [submission.essay]}

#     try:
#         response = requests.post(hf_space_url, json=payload, timeout=300)
#         response.raise_for_status()  # raises HTTPError if 4xx/5xx
#         hf_response = response.json()  # ← CALL the method
#         return {"hf_response": hf_response}

#     except requests.exceptions.Timeout:
#         raise HTTPException(status_code=504, detail="HuggingFace request timed out")

#     except requests.exceptions.RequestException as e:
#         raise HTTPException(status_code=500, detail=f"HuggingFace request failed: {str(e)}")
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from gradio_client import Client
import asyncio

router = APIRouter()

class EssaySubmission(BaseModel):
    essay: str

@router.get("/health")
def writing_model_health():
    return {"status": "ok"}

@router.post("/score_essay")
def score_essay(submission: EssaySubmission):
    try:
        client = Client("alphaprep/ielts-engine-2nd-iteration")
        inputs = [submission.essay]  # HF Space expects a list

        # Run predict in a separate thread (safe for AnyIO/FastAPI)
        result = asyncio.run(asyncio.to_thread(client.predict, inputs, api_name="/score_essay"))

        return {"success": True, "result": result}

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Hugging Face Gradio API failed: {str(e)}"
        )



