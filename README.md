# ⚖️ AI Courtroom: Objection!

An interactive, multi-round AI courtroom debate game built with **Python**, **FastAPI**, **Google Gemini API**, **SQLite**, and browser-native **Web Audio / Web Speech APIs**.

Players plead their case in Round 1, face cross-examination from a ruthless **AI Prosecutor** and a **Presiding Judge**, deliver a final rebuttal in Round 2, and receive a spoken verdict, jury credibility score, and public docket ruling.

## ✨ Key Features
- **Multi-Agent Role Orchestration:** Distinct AI personas (aggressive Prosecutor vs. authoritative Judge) reacting dynamically to user arguments.
- **Stateful 2-Round Trial Persistence:** Stores Round 1 transcripts and credibility scores in SQLite so the Judge evaluates Round 2 rebuttals in full context.
- **Strict Structured Outputs:** Uses Pydantic schemas (`RoundOneResponse` and `FinalVerdictResponse`) with Gemini's `response_schema` to guarantee reliable JSON verdicts.
- **Zero-Dependency Audio & Voice:** Synthesizes wood gavel slams, courtroom tension chords, and win/lose stingers via the Web Audio API, paired with persona-tuned Web Speech synthesis.
- **Public Court Docket:** Displays recent rulings with atomic upvote counters (`POST /cases/{id}/upvote`).

## 🛠️ Tech Stack
- **Backend:** Python, FastAPI, Uvicorn, Pydantic, SQLite
- **AI Engine:** Google GenAI SDK (`google-genai`)
- **Frontend:** Vanilla HTML/CSS/JavaScript, Web Audio API, Web Speech API

## 🚀 Run Locally
1. Clone the repository:
   ```bash
   git clone [https://github.com/kishores-tech/ai-courtroom.git](https://github.com/kishores-tech/ai-courtroom.git)
   cd ai-courtroom