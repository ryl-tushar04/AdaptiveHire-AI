import json
import requests
import os
import tempfile
from state import InterviewState

try:
    from moviepy.editor import VideoFileClip
except ImportError:
    VideoFileClip = None
# --- CONFIGURATION ---
GROQ_API_KEY = ""
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
MODEL_NAME = "llama-3.1-8b-instant"


def _check_api_key():
    if not GROQ_API_KEY:
        raise ValueError("❌ API KEY MISSING. Please open 'interview_agents.py' and paste your Groq API Key.")


def _query_llm(system_instruction: str, user_input: str, json_mode: bool = False) -> str:
    """Internal helper to send requests to Groq API."""
    _check_api_key()

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_input}
        ],
        "temperature": 0.3
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    try:
        response = requests.post(GROQ_URL, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            return "Error: 401 Unauthorized. Your API Key is incorrect or expired."
        return f"Error: {str(e)}"
    except Exception as e:
        return f"Error: {str(e)}"


# --- AUDIO TRANSCRIPTION ---
def perform_transcription(audio_bytes):
    """Transcribes audio using Groq's Distil-Whisper model."""
    _check_api_key()

    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    files = {
        "file": ("audio.wav", audio_bytes),
        "model": (None, "distil-whisper-large-v3-en"),
        "response_format": (None, "json")
    }

    try:
        response = requests.post(TRANSCRIPTION_URL, headers=headers, files=files)
        if response.status_code != 200:
            return f"Error {response.status_code}: {response.text}"
        return response.json().get("text", "")
    except Exception as e:
        return f"Error transcribing audio: {str(e)}"


# --- NEW: VIDEO PROCESSING ---
def process_video_and_transcribe(video_bytes):
    """
    1. Saves video bytes to a temp file.
    2. Extracts audio using MoviePy.
    3. Sends audio to Groq Whisper for STT.
    """
    if VideoFileClip is None:
        return "Error: 'moviepy' library not found. Please run: pip install moviepy"

    # Create a temporary file for the video
    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as temp_video:
        temp_video.write(video_bytes)
        temp_video_path = temp_video.name

    # Path for the extracted audio
    temp_audio_path = temp_video_path.replace(".mp4", ".wav")

    try:
        # Load video and extract audio
        video_clip = VideoFileClip(temp_video_path)
        if video_clip.audio is None:
            return "Error: No audio track found in the video."

        # Write audio to wav file
        video_clip.audio.write_audiofile(temp_audio_path, codec='pcm_s16le', verbose=False, logger=None)
        video_clip.close()

        # Read the extracted audio bytes
        with open(temp_audio_path, "rb") as audio_file:
            audio_bytes = audio_file.read()

        # Perform Transcription
        return perform_transcription(audio_bytes)

    except Exception as e:
        return f"Error processing video: {str(e)}"

    finally:
        # Cleanup temp files
        if os.path.exists(temp_video_path):
            os.remove(temp_video_path)
        if os.path.exists(temp_audio_path):
            os.remove(temp_audio_path)


# --- AGENTS ---

def run_resume_parser(state: InterviewState):
    prompt = f"Extract technical skills from this text. Return JSON {{'skills': []}}. Text: {state['resume_text']}"
    raw_response = _query_llm("You are an Expert Resume Parser.", prompt, json_mode=True)
    try:
        data = json.loads(raw_response)
        skills = data.get("skills", ["General"])
    except:
        skills = ["General"]
    return {"candidate_skills": skills, "difficulty_level": "Medium", "questions_asked_count": 0,
            "interaction_history": [{"event": "Resume Parsed", "details": str(skills)}]}


def run_question_generator(state: InterviewState):
    skill = state["candidate_skills"][0] if state["candidate_skills"] else "General"
    difficulty = state["difficulty_level"]
    prompt = f"Ask one {difficulty}-level interview question about {skill}. Be concise."
    question = _query_llm("You are a Technical Interviewer. Ask exactly one question.", prompt)
    return {"current_question": question, "questions_asked_count": state["questions_asked_count"] + 1,
            "interaction_history": [{"event": "Question Asked", "difficulty": difficulty}]}


def run_answer_evaluator(state: InterviewState):
    q = state["current_question"]
    a = state["candidate_answer"]
    prompt = f"Q: {q}\nA: {a}\nRate 1-10. Return JSON {{'score': int, 'feedback': str}}"
    raw_response = _query_llm("You are a strict Technical Grader.", prompt, json_mode=True)
    try:
        data = json.loads(raw_response)
        score = data.get("score", 5)
        feedback = data.get("feedback", "No feedback.")
    except:
        score = 5
        feedback = "Error parsing."

    new_diff = "Medium"
    if score < 5: new_diff = "Easy"
    if score > 8: new_diff = "Hard"
    return {"current_score": score, "difficulty_level": new_diff,
            "interaction_history": [{"event": "Answer Graded", "score": score, "feedback": feedback}]}


def run_final_reporter(state: InterviewState):
    history = str(state["interaction_history"])
    prompt = f"Write a Hired/Rejected decision based on this history: {history}"
    report = _query_llm("You are a Hiring Manager. Be professional.", prompt)
    return {"final_hiring_report": report, "is_interview_done": True}