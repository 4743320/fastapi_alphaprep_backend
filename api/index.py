from fastapi import FastAPI
import os
import json
import firebase_admin
from firebase_admin import credentials, firestore
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from fastapi import HTTPException
from api.writing_score import router as writing_router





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

app.include_router(writing_router, prefix='/model', tags=['writing'])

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


@app.get('/reading_passages/')
def get_all_reading_passages():
     passages= db.collection('reading_passages').stream()
     psg=[passage.to_dict() for passage in passages]
     return{'Passage': psg}

@app.get('/ielts_fulltest_Qnans/{test_id}')
def getallanswers(test_id: str):
     try:
          answers= db.collection('ielts_fulltest_question_answers').stream()
          for answer in answers:
               ans= answer.to_dict()
               if ans['test_id']==answer[test_id]:
                    return ans
               return{'error', "Answers Not Found"}
     except Exception as e:
          return{'error', str(e)}

# SHORT VERSION OF FULL TEST ANSWERS


@app.get('/ielts_fulltest_ans/{test_id}')
def get_all_answers(test_id:str):
     try:
          doc_ref=db.collection("ielts_fulltest_question_answers").document(test_id)
          doc= doc_ref.get()

          if not doc.exists:
               raise HTTPException(status_code=404 , detail='Answers Not Found')
        
          return doc.to_dict()
     except Exception as e:
          raise HTTPException(status_code=500, detail=str(e))



# @app.get('/reading_passages/{passage_id}')
# def get_reading_passage(passage_id:str):
#     try:
#         passages = db.collection('reading_passages').stream()
#         for passage in passages:
#             p= passage.to_dict()
#             if p['id']==passage_id:
#                return p     
#         return {"error": "Passage Not Found"}
#     except Exception as e:
#             return{'error':str(e)}

@app.get('/reading_passages/{passage_id}')
def get_reading_passage(passage_id: str):
    try:
        doc = db.collection('reading_passages').document(passage_id).get()

        if not doc.exists:
            return {"error": "Passage Not Found"}

        return doc.to_dict()

    except Exception as e:
        return {"error": str(e)}

# @app.post("/submit_fulltest/{test_id}")
# def submit_fulltest(test_id: str, submission: SubmitAnswers):
#     try:
#         doc_ref = db.collection("ielts_fulltest_question_answers").document(test_id)
#         doc = doc_ref.get()
#         if not doc.exists:
#             return {"error": "Test not found"}

#         test_data = doc.to_dict()
#         sections = test_data.get("sections", {})

#         # Build correct answers dict per section
#         correct_answers_by_section = {}
#         for section_name, section_data in sections.items():
#             correct_answers = {}
#             for part_name, part_questions in section_data.items():
#                 for q in part_questions:
#                     qid = str(q["id"]).strip()
#                     ans = str(q["answer"]).strip().lower()
#                     correct_answers[qid] = ans
#             correct_answers_by_section[section_name] = correct_answers

#         # Initialize scores
#         scores = {section: 0 for section in sections}
#         totals = {section: len(correct_answers_by_section[section]) for section in sections}

#         # Check user answers
#         for user_ans in submission.answers:
#             qid = str(user_ans.question_id).strip()
#             answer = user_ans.answer.strip().lower()
#             for section, correct_answers in correct_answers_by_section.items():
#                 if qid in correct_answers:
#                     options = [o.strip() for o in correct_answers[qid].split("/")]
#                     if answer in options:
#                         scores[section] += 1

#         total_score = sum(scores.values())
#         total_questions = sum(totals.values())

#         return {
#             "test_id": test_id,
#             "scores_by_section": scores,
#             "total_score": total_score,
#             "total_questions": total_questions
#         }

#     except Exception as e:
#         return {"error": str(e)}


@app.post('/submit_fulltest/{test_id}')
def submit_fulltest(test_id: str, submission: SubmitAnswers):
    try:
        # Get the test document
        doc_ref = db.collection('ielts_fulltest_question_answers').document(test_id)
        doc = doc_ref.get()
        if not doc.exists:
            return {'error': 'Test not found'}

        test_data = doc.to_dict()
        sections = test_data.get('sections', {})

        # Build correct answers dict per section
        correct_answer_by_section = {}
        for section_name, section_data in sections.items():
            correct_answers = {}
            for part_name, part_questions in section_data.items():
                for q in part_questions:
                    qid = str(q['id']).strip()
                    ans = str(q['answer']).strip().lower()
                    correct_answers[qid] = ans
            correct_answer_by_section[section_name] = correct_answers

        # Initialize scores
        scores = {'listening': 0, 'reading': 0}
        totals = {
            'listening': len(correct_answer_by_section.get('Listening', {})),
            'reading': len(correct_answer_by_section.get('Reading', {}))
        }

        # Check user answers
        for user_ans in submission.answers:
            qid = str(user_ans.question_id).strip()
            answer = user_ans.answer.strip().lower()
            for section in ['listening', 'reading']:
                correct_answers = correct_answer_by_section.get(section.capitalize(), {})
                if qid in correct_answers:
                    options = [o.strip() for o in correct_answers[qid].split("/")]
                    if answer in options:
                        scores[section] += 1

        total_score = scores['listening'] + scores['reading']
        total_questions = totals['listening'] + totals['reading']

        return {
            'test_id': test_id,
            'scores_by_section': scores,
            'total_score': total_score,
            'total_questions': total_questions
        }

    except Exception as e:
        return {'error': str(e)}
    