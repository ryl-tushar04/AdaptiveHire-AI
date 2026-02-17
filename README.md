# 📹 AdaptiveHire: AI Video Interviewer

AdaptiveHire is an intelligent, full-stack AI interviewing platform designed to simulate real-world technical interviews. It leverages **Multi-Agent AI** to parse resumes, generate context-aware questions, and evaluate candidate responses via Voice or Video inputs in real-time.

---

## 🚀 Key Features

- **📄 Intelligent Resume Parsing** — Automatically extracts technical skills from raw text to tailor the interview focus.

- **🗣️ Voice-First Interaction**
  - **Text-to-Speech (TTS):** The AI interviewer reads questions aloud using Google TTS.
  - **Speech-to-Text (STT):** Candidates can answer using their microphone, with real-time transcription powered by Groq Whisper.

- **📹 Dual-Mode Input**
  - **Live Voice Mode:** Immediate interaction with a "Selfie Mirror" for interview presence.
  - **Video Upload Mode:** Upload pre-recorded video answers (MP4/MOV). The system extracts audio, transcribes it, and evaluates the content.

- **🧠 Adaptive Difficulty Engine** — The AI adjusts question complexity (Easy / Medium / Hard) based on the candidate's performance score (1–10) after every turn.

- **📊 Comprehensive Reporting** — Generates a detailed **Hired** or **Rejected** decision with specific feedback at the end of the session.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| LLM Engine | Llama 3.3 (via Groq API) |
| Transcription | Distil-Whisper (via Groq) |
| Text-to-Speech | gTTS (Google Text-to-Speech) |
| Video Processing | moviepy (audio extraction) |
| Orchestration | LangGraph (state management) |

---

## 📂 Project Structure

The project is modularized into four key files:

| File | Description |
|---|---|
| `interview_app.py` | **Entry Point.** The Streamlit frontend handling UI, Audio/Video recording, and TTS playback. |
| `interview_agents.py` | **The Brain.** Contains specific agent functions for Parsing, Generating, Evaluating, and Reporting, plus Groq API wrappers. |
| `interview_state.py` | **The Memory.** Defines the shared state dictionary (Schema) used to track interview history and scores. |
| `interview_workflow.py` | **The Flow.** Defines the LangGraph architecture connecting the agents (Parser → Generator → Evaluator). |

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/adaptive-hire.git
cd adaptive-hire
```

### 2. Install Dependencies

Ensure you have **Python 3.9+** installed.

```bash
pip install streamlit requests gTTS moviepy langgraph
```

### 3. Configure API Key

You need a free API key from [Groq Console](https://console.groq.com).

1. Open `interview_agents.py`.
2. Paste your key into the configuration section:

```python
GROQ_API_KEY = "gsk_your_key_here"
```

### 4. Run the Application

```bash
streamlit run interview_app.py
```

---

## 🖥️ Usage Guide

1. **Upload Stage** — Paste your text-based resume into the text area and click **Start Interview**. The AI will analyze your skills.

2. **Interview Stage**
   - **Listen:** The AI will speak the question aloud.
   - **Respond:**
     - **Tab 1 – Live Voice:** Click the microphone icon to record your answer directly.
     - **Tab 2 – Video Upload:** Upload a video file of yourself answering.
   - **Submit:** Click **"Submit"** to receive instant grading and feedback.

3. **Report Stage** — After the question limit (default: 3) is reached, view your final hiring decision and detailed feedback.

---

## 📄 License

This project is open-source and available under the [MIT License](LICENSE).
