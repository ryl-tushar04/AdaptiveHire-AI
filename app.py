import reflex as rx
import asyncio
import os
import time
import base64
from io import BytesIO
from gtts import gTTS
from typing import List, Dict, Any

# Import your existing backend logic
from agents import (
    run_resume_parser,
    run_question_generator,
    run_answer_evaluator,
    run_final_reporter,
    perform_transcription,
    process_video_and_transcribe
)

# Constants
AI_AVATAR_URL = "https://cdn-icons-png.flaticon.com/512/4712/4712027.png"

# --- CUSTOM REACT COMPONENT INSTRUCTIONS ---
# To enable the Native Video Recorder, you MUST create a file named
# 'assets/video_recorder.js.js' in your project folder with the following code:


class VideoRecorder(rx.Component):
    """
    Reflex wrapper for the custom React VideoRecorder component.
    """
    library = "/video_recorder.js.js"  # This looks for assets/video_recorder.js.js
    tag = "VideoRecorder"
    is_default = True

    # Event handler passing the base64 string
    on_recording_complete: rx.EventHandler[lambda e: [e]]


class InterviewState(rx.State):
    """
    Reflex State Management (replaces st.session_state)
    """
    # Application State
    current_stage: str = "UPLOAD_STAGE"
    is_processing: bool = False

    # Interview Memory
    resume_text: str = ""
    candidate_skills: List[str] = []
    current_question: str = ""
    candidate_answer: str = ""
    interaction_history: List[Dict[str, Any]] = []
    current_score: int = 0
    difficulty_level: str = "Medium"
    questions_asked_count: int = 0
    max_questions_limit: int = 3
    final_hiring_report: str = ""
    is_interview_done: bool = False

    # UI Helpers
    audio_url: str = ""
    last_transcription: str = ""

    def get_memory_dict(self) -> dict:
        """Helper to convert Reflex State to the dict format agents expect."""
        return {
            "resume_text": self.resume_text,
            "candidate_skills": self.candidate_skills,
            "current_question": self.current_question,
            "candidate_answer": self.candidate_answer,
            "interaction_history": self.interaction_history,
            "current_score": self.current_score,
            "difficulty_level": self.difficulty_level,
            "questions_asked_count": self.questions_asked_count,
            "max_questions_limit": self.max_questions_limit,
            "final_hiring_report": self.final_hiring_report,
            "is_interview_done": self.is_interview_done
        }

    def update_from_dict(self, updates: dict):
        """Helper to merge agent results back into Reflex State."""
        if "candidate_skills" in updates: self.candidate_skills = updates["candidate_skills"]
        if "current_question" in updates:
            self.current_question = updates["current_question"]
            self.generate_tts(self.current_question)
        if "candidate_answer" in updates: self.candidate_answer = updates["candidate_answer"]
        if "interaction_history" in updates: self.interaction_history = updates["interaction_history"]
        if "current_score" in updates: self.current_score = updates["current_score"]
        if "difficulty_level" in updates: self.difficulty_level = updates["difficulty_level"]
        if "questions_asked_count" in updates: self.questions_asked_count = updates["questions_asked_count"]
        if "final_hiring_report" in updates: self.final_hiring_report = updates["final_hiring_report"]
        if "is_interview_done" in updates: self.is_interview_done = updates["is_interview_done"]

    def generate_tts(self, text: str):
        """Generates TTS audio and sets the URL for the frontend player."""
        try:
            tts = gTTS(text=text, lang='en')
            # In a real app, save to 'assets' folder
            # For this demo, we assume an assets folder exists
            if not os.path.exists("assets"):
                os.makedirs("assets")

            filename = f"question_{int(time.time())}.mp3"
            tts.save(f"assets/{filename}")
            self.audio_url = f"/{filename}"
        except Exception as e:
            print(f"TTS Error: {e}")

    # --- EVENT HANDLERS ---

    async def start_interview(self):
        if not self.resume_text.strip():
            return rx.window_alert("Please paste your resume text.")

        self.is_processing = True
        yield

        memory = self.get_memory_dict()

        # Run Parser
        updates = run_resume_parser(memory)
        self.update_from_dict(updates)

        # Run Generator
        # Update memory with parser results first
        memory = self.get_memory_dict()
        q_updates = run_question_generator(memory)
        self.update_from_dict(q_updates)

        self.current_stage = "INTERVIEW_STAGE"
        self.is_processing = False

    async def handle_video_upload(self, files: List[rx.UploadFile]):
        self.is_processing = True
        yield

        for file in files:
            upload_data = await file.read()
            # Process video using the existing agent function
            transcription = process_video_and_transcribe(upload_data)
            if "Error" not in transcription:
                self.candidate_answer = transcription
                self.last_transcription = transcription
            else:
                rx.window_alert(transcription)

        self.is_processing = False

    async def handle_audio_upload(self, files: List[rx.UploadFile]):
        self.is_processing = True
        yield

        for file in files:
            upload_data = await file.read()
            transcription = perform_transcription(upload_data)
            if "Error" not in transcription:
                self.candidate_answer = transcription
                self.last_transcription = transcription
            else:
                rx.window_alert(transcription)

        self.is_processing = False

    async def handle_custom_video_recording(self, base64_data: str):
        """Handles base64 video data from the custom React component."""
        self.is_processing = True
        yield

        # Strip the data url prefix if present
        if "," in base64_data:
            header, encoded = base64_data.split(",", 1)
        else:
            encoded = base64_data

        try:
            video_bytes = base64.b64decode(encoded)
            # Use the backend video processor (extract audio -> transcribe)
            transcription = process_video_and_transcribe(video_bytes)

            if "Error" not in transcription:
                self.candidate_answer = transcription
                self.last_transcription = transcription
            else:
                rx.window_alert(transcription)
        except Exception as e:
            rx.window_alert(f"Processing Error: {e}")

        self.is_processing = False

    async def submit_answer(self):
        if not self.candidate_answer:
            return rx.window_alert("Please provide an answer.")

        self.is_processing = True
        yield

        memory = self.get_memory_dict()

        # Evaluate
        eval_updates = run_answer_evaluator(memory)
        self.update_from_dict(eval_updates)

        # Check Limits
        if self.questions_asked_count >= self.max_questions_limit:
            # Report
            memory = self.get_memory_dict()
            rep_updates = run_final_reporter(memory)
            self.update_from_dict(rep_updates)
            self.current_stage = "REPORT_STAGE"
        else:
            # Next Question
            memory = self.get_memory_dict()
            q_updates = run_question_generator(memory)
            self.update_from_dict(q_updates)
            self.candidate_answer = ""  # Clear input
            self.last_transcription = ""

        self.is_processing = False

    def restart(self):
        self.reset()


# --- UI COMPONENTS ---

def sidebar():
    return rx.box(
        rx.heading("📊 Interview Status", size="4", margin_bottom="4"),
        rx.text(f"Difficulty: {InterviewState.difficulty_level}", weight="bold"),
        rx.text(f"Question: {InterviewState.questions_asked_count} / {InterviewState.max_questions_limit}"),
        rx.progress(
            value=InterviewState.questions_asked_count,
            max=InterviewState.max_questions_limit,
            width="100%",
            margin_top="2"
        ),
        padding="4",
        bg="gray.50",
        height="100vh",
        width="250px",
        display=["none", "none", "block"]  # Hide on mobile
    )


def upload_stage():
    return rx.center(
        rx.vstack(
            rx.heading("👋 Welcome to AdaptiveHire", size="6"),
            rx.text("Upload your resume to begin the AI interview."),
            rx.text_area(
                placeholder="Paste Resume Text Here...",
                value=InterviewState.resume_text,
                on_change=InterviewState.set_resume_text,
                width="100%",
                height="200px",
            ),
            rx.button(
                "🚀 Start Interview",
                on_click=InterviewState.start_interview,
                size="3",
                width="100%",
                loading=InterviewState.is_processing
            ),
            max_width="600px",
            width="100%",
            padding="6",
            bg="white",
            border_radius="lg",
            box_shadow="lg"
        ),
        height="100vh",
        bg="gray.100"
    )


def interview_stage():
    return rx.flex(
        # Left: AI
        rx.box(
            rx.vstack(
                rx.heading("🤖 AI Interviewer", size="4"),
                rx.image(src=AI_AVATAR_URL, width="150px"),
                rx.box(
                    rx.text(InterviewState.current_question, font_style="italic", font_size="lg"),
                    padding="4",
                    bg="blue.50",
                    border_radius="md",
                    border_left="4px solid blue"
                ),
                rx.audio(url=InterviewState.audio_url, controls=True, autoplay=True, width="100%"),
            ),
            flex="1",
            padding="6",
            bg="white",
            margin="2",
            border_radius="md"
        ),
        # Right: User
        rx.box(
            rx.tabs.root(
                rx.tabs.list(
                    rx.tabs.trigger("📹 Video Recording", value="record"),
                    rx.tabs.trigger("📁 File Upload", value="upload"),
                ),
                rx.tabs.content(
                    rx.vstack(
                        rx.text("Record your answer live. (Requires assets/video_recorder.js.js)"),
                        # The Custom Component
                        VideoRecorder.create(on_recording_complete=InterviewState.handle_custom_video_recording),

                        rx.cond(
                            InterviewState.last_transcription != "",
                            rx.box(
                                rx.text("Transcribed:", weight="bold"),
                                rx.text(InterviewState.last_transcription),
                                bg="green.50",
                                padding="2",
                                border_radius="md"
                            )
                        ),
                        margin_top="4"
                    ),
                    value="record",
                ),
                rx.tabs.content(
                    rx.vstack(
                        rx.text("Upload a pre-recorded video or audio file."),
                        rx.upload(
                            rx.button("Select Video/Audio File"),
                            id="video_upload",
                            on_drop=InterviewState.handle_video_upload,
                            border="1px dotted gray",
                            padding="4"
                        ),
                        rx.text_area(
                            placeholder="Type answer or wait for transcription...",
                            value=InterviewState.candidate_answer,
                            on_change=InterviewState.set_candidate_answer,
                            height="150px"
                        ),
                        margin_top="4"
                    ),
                    value="upload",
                ),
                defaultValue="record",
                width="100%"
            ),
            rx.button(
                "Submit Answer",
                on_click=InterviewState.submit_answer,
                margin_top="4",
                size="3",
                width="100%",
                loading=InterviewState.is_processing
            ),
            flex="1",
            padding="6",
            bg="white",
            margin="2",
            border_radius="md"
        ),
        width="100%",
        height="100vh",
        bg="gray.100",
        direction=["column", "row"]
    )


def report_stage():
    return rx.center(
        rx.vstack(
            rx.heading("📋 Hiring Decision", size="6"),
            rx.markdown(InterviewState.final_hiring_report),
            rx.button("Start New Candidate", on_click=InterviewState.restart, size="3"),
            max_width="800px",
            padding="8",
            bg="white",
            border_radius="lg",
            box_shadow="lg"
        ),
        height="100vh",
        bg="gray.100"
    )


def index():
    return rx.flex(
        sidebar(),
        rx.box(
            rx.cond(
                InterviewState.current_stage == "UPLOAD_STAGE",
                upload_stage(),
                rx.cond(
                    InterviewState.current_stage == "INTERVIEW_STAGE",
                    interview_stage(),
                    report_stage()
                )
            ),
            flex="1",
            height="100vh",
            overflow="auto"
        ),
        width="100%"
    )


app = rx.App()
app.add_page(index, title="AdaptiveHire Reflex")