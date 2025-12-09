from fastapi import FastAPI
import os
import json
import firebase_admin
from firebase_admin import credentials, firestore
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List



origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://192.168.1.100:3000",
    "https://alpha-perp.netlify.app",
    "https://alpha-prep-mc19.vercel.app"
]


# firebase Setup
firebase_json= os.environ.get("FIREBASE_CREDENTIALS")
cred_dict= json.loads(firebase_json)
cred_dict["private_key"] = cred_dict["private_key"].replace("\\n", "\n")
cred = credentials.Certificate(cred_dict)
firebase_admin.initialize_app(cred)




app= FastAPI()

db = firestore.client()

app.add_middleware(
        CORSMiddleware, 
        allow_origins= origins,
        allow_credentials=True,
        allow_headers=["*"],
        allow_methods=["*"] #GET/POST/PUT/DELETE

)

class Answer(BaseModel):
        question_id:str
        answer:str

class SubmitAnswers(BaseModel):
        answers:List[Answer]



@app.get("/")
def health_check():
        return{"status": "ok", "message": "FastAPI running on Vercel!"}

@app.get("/questions")
def get_questions():
        docs= db.collection("questions").stream()
        questions=[doc.to_dict() for doc in docs ]
        return{"questions":questions}

@app.post('/submit/{test_id}/{section}')
def submit_answers(test_id: str, section: str, submission: SubmitAnswers):
    try:
        doc_ref = db.collection('ielts-questions_answers').document(test_id)
        doc = doc_ref.get()

        if not doc.exists:
            return {"error": "test not found"}

        test_data = doc.to_dict()

        sections = test_data.get("sections", {})

        if section not in sections:
            return {"error": f"Section '{section}' not found in this test"}

        section_data = sections[section]

        correct_answers = {}

        # build all correct answers for this specific section only
        for part_name, part_questions in section_data.items():
            for q in part_questions:
                qid = str(q["id"]).strip()
                correct_ans = str(q["answer"]).strip().lower()
                correct_answers[qid] = correct_ans

        score = 0

        for ans in submission.answers:
            qid = str(ans.question_id).strip()
            user_ans = ans.answer.strip().lower()

            if qid in correct_answers:
                correct = correct_answers[qid]
                correct_options = [c.strip() for c in correct.split('/')]

                if user_ans in correct_options:
                    score += 1

        return {
            "test_id": test_id,
            "section": section,
            "score": score,
            "total_questions": len(correct_answers),
        }

    except Exception as e:
        return {"error": str(e)}
