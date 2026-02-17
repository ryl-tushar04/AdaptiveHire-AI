import streamlit as st
import time
from io import BytesIO
from gtts import gTTS
from interview_agents import (
    run_resume_parser, 
    run_question_generator, 
    run_answer_evaluator, 
    run_final_reporter,
    perform_transcription,
    process_video_and_transcribe
)

# Constants
AI_AVATAR_URL = "https://cdn-icons-png.flaticon.com/512/4712/4712027.png"

def text_to_speech_audio(text):
    """Generates audio bytes from text using Google TTS."""
    try:
        tts = gTTS(text=text, lang='en')
        audio_buffer = BytesIO()
        tts.write_to_fp(audio_buffer)
        return audio_buffer
    except Exception as e:
        # Fail silently if TTS has network issues, just return None
        return None

def main():
    st.set_page_config(page_title="AdaptiveHire", layout="wide", page_icon="📹")
    st.title("📹 AdaptiveHire: Video Interview")

    # --- INITIALIZE SESSION STATE ---
    if "interview_memory" not in st.session_state:
        st.session_state.interview_memory = {
            "resume_text": "",
            "candidate_skills": [],
            "current_question": "",
            "candidate_answer": "",
            "interaction_history": [],
            "current_score": 0,
            "difficulty_level": "Medium",
            "questions_asked_count": 0,
            "max_questions_limit": 3,
            "final_hiring_report": "",
            "is_interview_done": False
        }
        st.session_state.current_stage = "UPLOAD_STAGE"
        st.session_state.audio_played = False 

    # --- SIDEBAR STATUS ---
    with st.sidebar:
        st.header("📊 Interview Panel")
        st.metric("Current Difficulty", st.session_state.interview_memory['difficulty_level'])
        
        count = st.session_state.interview_memory['questions_asked_count']
        total = st.session_state.interview_memory['max_questions_limit']
        st.progress(count / total, text=f"Question {count} of {total}")
        
        if st.session_state.interview_memory['candidate_skills']:
            st.write("**Detected Skills:**")
            st.caption(", ".join(st.session_state.interview_memory['candidate_skills'][:5]))

    # --- STAGE 1: RESUME UPLOAD ---
    if st.session_state.current_stage == "UPLOAD_STAGE":
        st.info("👋 Welcome! Upload your resume text to configure the AI.")
        resume_text = st.text_area("Paste Resume / CV Text:", height=200)
        
        if st.button("🚀 Start Interview", use_container_width=True):
            if not resume_text.strip():
                st.error("Please paste your resume text first.")
            else:
                st.session_state.interview_memory["resume_text"] = resume_text
                with st.spinner("AI is analyzing your profile..."):
                    # 1. Parse Resume
                    updates = run_resume_parser(st.session_state.interview_memory)
                    st.session_state.interview_memory.update(updates)
                    
                    # 2. Generate First Question
                    q_updates = run_question_generator(st.session_state.interview_memory)
                    st.session_state.interview_memory.update(q_updates)
                    
                    st.session_state.current_stage = "INTERVIEW_STAGE"
                    st.rerun()

    # --- STAGE 2: INTERVIEW LOOP ---
    elif st.session_state.current_stage == "INTERVIEW_STAGE":
        
        col1, col2 = st.columns(2)
        
        # --- LEFT COLUMN: AI INTERVIEWER ---
        with col1:
            st.markdown("### 🤖 AI Interviewer")
            st.image(AI_AVATAR_URL, width=150)
            
            question_text = st.session_state.interview_memory["current_question"]
            
            # Display Question
            st.success(f"**Question {st.session_state.interview_memory['questions_asked_count']}:**")
            st.markdown(f"### *{question_text}*")
            
            # Auto-play Audio (Once per question)
            if not st.session_state.audio_played:
                audio_data = text_to_speech_audio(question_text)
                if audio_data:
                    st.audio(audio_data, format="audio/mp3", autoplay=True)
                st.session_state.audio_played = True

        # --- RIGHT COLUMN: CANDIDATE INPUT ---
        with col2:
            st.markdown("### 👨‍💻 Your Response")
            
            # Use Tabs for flexible input methods
            tab_voice, tab_video = st.tabs(["🎤 Live Voice", "📹 Video Upload"])
            
            final_transcript = None

            # --- TAB 1: LIVE VOICE ---
            with tab_voice:
                st.caption("Record your answer immediately.")
                # 'Selfie' camera for immersion (doesn't record video to server)
                st.camera_input("Selfie Mirror", label_visibility="collapsed")
                
                audio_value = st.audio_input("Record Answer")
                if audio_value:
                    with st.spinner("Transcribing audio..."):
                        text = perform_transcription(audio_value.getvalue())
                        if "Error" not in text:
                            st.info(f"**Transcribed:** {text}")
                            if st.button("Submit Voice Answer", type="primary"):
                                final_transcript = text
                        else:
                            st.error(text)

            # --- TAB 2: VIDEO UPLOAD ---
            with tab_video:
                st.caption("Upload a video file (MP4/MOV). We will extract the audio.")
                video_file = st.file_uploader("Upload Video", type=["mp4", "mov", "avi"])
                
                if video_file:
                    st.video(video_file)
                    if st.button("Process Video & Submit", type="primary"):
                        with st.spinner("Extracting audio & transcribing..."):
                            text = process_video_and_transcribe(video_file.getvalue())
                            if "Error" not in text:
                                st.info(f"**Transcribed:** {text}")
                                final_transcript = text
                            else:
                                st.error(text)

            # --- SUBMISSION LOGIC ---
            if final_transcript:
                st.session_state.interview_memory["candidate_answer"] = final_transcript
                
                with st.spinner("AI is grading your answer..."):
                    # 1. Evaluate
                    eval_updates = run_answer_evaluator(st.session_state.interview_memory)
                    st.session_state.interview_memory.update(eval_updates)
                    
                    # Show Score Toast
                    score = eval_updates["interaction_history"][0]["score"]
                    st.toast(f"Score: {score}/10", icon="✅")
                    
                    # 2. Check Loop Limits
                    counts = st.session_state.interview_memory["questions_asked_count"]
                    limit = st.session_state.interview_memory["max_questions_limit"]
                    
                    if counts >= limit:
                        # Generate Final Report
                        rep_updates = run_final_reporter(st.session_state.interview_memory)
                        st.session_state.interview_memory.update(rep_updates)
                        st.session_state.current_stage = "REPORT_STAGE"
                    else:
                        # Generate Next Question
                        q_updates = run_question_generator(st.session_state.interview_memory)
                        st.session_state.interview_memory.update(q_updates)
                        st.session_state.audio_played = False # Reset audio flag
                    
                    time.sleep(1)
                    st.rerun()

    # --- STAGE 3: FINAL REPORT ---
    elif st.session_state.current_stage == "REPORT_STAGE":
        st.balloons()
        st.header("📋 Hiring Decision Report")
        
        with st.container(border=True):
            st.markdown(st.session_state.interview_memory["final_hiring_report"])
        
        if st.button("Start New Candidate"):
            st.session_state.clear()
            st.rerun()

if __name__ == "__main__":
    main()
