import os
import json
import sqlite3
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

app = FastAPI(title="AI Courtroom")
client = genai.Client()
MODEL_ID = "gemini-3.5-flash-lite"  # Fast, sharp reasoning for live banter

DB_PATH = "courtroom.db"


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_code TEXT UNIQUE,
                charge TEXT NOT NULL,
                opening_statement TEXT NOT NULL,
                prosecutor_attack TEXT NOT NULL,
                judge_question TEXT NOT NULL,
                user_rebuttal TEXT,
                verdict TEXT,
                credibility_score INTEGER,
                sentence TEXT,
                judge_remarks TEXT,
                upvotes INTEGER DEFAULT 0,
                created_at TEXT
            )
        """)


init_db()


# --- Pydantic Structured Output Schemas ---
class RoundOneResponse(BaseModel):
    prosecutor_attack: str = Field(
        description="Sharp, dramatic, witty 2-3 sentence attack by the Prosecutor exposing flaws in the user's opening statement."
    )
    judge_question: str = Field(
        description="A tough, direct 1-2 sentence follow-up question from the Judge demanding clarification or evidence."
    )
    initial_credibility: int = Field(
        ge=10, le=85, description="Starting jury credibility percentage between 10 and 85."
    )


class FinalVerdictResponse(BaseModel):
    verdict: str = Field(
        description="Must be one of: 'NOT GUILTY', 'GUILTY AS CHARGED', or 'CONTEMPT OF COURT'"
    )
    credibility_score: int = Field(
        ge=0, le=100, description="Final jury credibility score from 0 to 100."
    )
    sentence: str = Field(
        description="A punchy, hilarious, creative sentence or reward (1 sentence)."
    )
    judge_remarks: str = Field(
        description="Dramatic 2-3 sentence final ruling summarizing why the user won or lost based on their rebuttal."
    )


# --- Request Models ---
class StartTrialRequest(BaseModel):
    charge: str = Field(..., min_length=5, max_length=200)
    opening_statement: str = Field(..., min_length=10, max_length=800)


class RebuttalRequest(BaseModel):
    case_id: int
    user_rebuttal: str = Field(..., min_length=5, max_length=800)


# --- Endpoints ---
@app.get("/")
def serve_ui():
    return FileResponse("index.html")


@app.post("/trial/start")
def start_trial(req: StartTrialRequest):
    prompt = f"""
    You are simulating a dramatic, witty courtroom trial.
    THE CHARGE / DISPUTE: {req.charge}
    DEFENDANT'S OPENING STATEMENT: {req.opening_statement}

    1. As the RUTHLESS PROSECUTOR, tear apart their logic, spot any exaggeration, and cross-examine them sharply.
    2. As the NO-NONSENSE JUDGE, ask one piercing question they must answer in their rebuttal to survive.
    Keep it punchy, entertaining, and grounded in what they actually wrote.
    """

    response = client.models.generate_content(
        model=MODEL_ID,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=RoundOneResponse,
            temperature=0.8,
        ),
    )

    data = json.loads(response.text)
    case_code = f"CR-{datetime.now().strftime('%H%M%S')}"

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            INSERT INTO cases (case_code, charge, opening_statement, prosecutor_attack, judge_question, credibility_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case_code,
                req.charge,
                req.opening_statement,
                data["prosecutor_attack"],
                data["judge_question"],
                data["initial_credibility"],
                datetime.utcnow().isoformat(),
            ),
        )
        case_id = cur.lastrowid

    return {
        "case_id": case_id,
        "case_code": case_code,
        "prosecutor_attack": data["prosecutor_attack"],
        "judge_question": data["judge_question"],
        "credibility_score": data["initial_credibility"],
    }


@app.post("/trial/verdict")
def deliver_verdict(req: RebuttalRequest):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM cases WHERE id = ?", (req.case_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Case not found")

    prompt = f"""
    You are the PRESIDING JUDGE delivering the final ruling in a dramatic, entertaining courtroom trial.
    THE CHARGE / DISPUTE: {row['charge']}
    DEFENDANT'S OPENING STATEMENT: {row['opening_statement']}
    PROSECUTOR'S ATTACK: {row['prosecutor_attack']}
    YOUR QUESTION TO DEFENDANT: {row['judge_question']}
    DEFENDANT'S FINAL REBUTTAL: {req.user_rebuttal}

    Judge whether the defendant actually answered your question and defeated the Prosecutor's point.
    - If their rebuttal is clever, logical, or genuinely funny, rule 'NOT GUILTY' with a high score.
    - If they dodged the question or contradicted themselves, rule 'GUILTY AS CHARGED' or 'CONTEMPT OF COURT'.
    """

    response = client.models.generate_content(
        model=MODEL_ID,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=FinalVerdictResponse,
            temperature=0.85,
        ),
    )

    data = json.loads(response.text)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            UPDATE cases
            SET user_rebuttal = ?, verdict = ?, credibility_score = ?, sentence = ?, judge_remarks = ?
            WHERE id = ?
            """,
            (
                req.user_rebuttal,
                data["verdict"],
                data["credibility_score"],
                data["sentence"],
                data["judge_remarks"],
                req.case_id,
            ),
        )

    return {
        "case_id": req.case_id,
        "case_code": row["case_code"],
        "charge": row["charge"],
        **data,
    }


@app.get("/cases/recent")
def get_recent_cases():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, case_code, charge, verdict, credibility_score, sentence, judge_remarks, upvotes
            FROM cases
            WHERE verdict IS NOT NULL
            ORDER BY id DESC
            LIMIT 10
            """
        ).fetchall()
    return [dict(r) for r in rows]


@app.post("/cases/{case_id}/upvote")
def upvote_case(case_id: int):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("UPDATE cases SET upvotes = upvotes + 1 WHERE id = ?", (case_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Case not found")
        score = conn.execute("SELECT upvotes FROM cases WHERE id = ?", (case_id,)).fetchone()[0]
    return {"case_id": case_id, "upvotes": score}