from typing import TypedDict, List, Annotated
import operator


class InterviewState(TypedDict):
    """
    The shared memory for the interview process.
    """
    resume_text: str  # The text content of the uploaded resume
    candidate_skills: List[str]  # List of extracted skills (e.g., ['Python', 'AWS'])

    current_question: str  # The specific question being asked right now
    candidate_answer: str  # The user's answer to that question

    # History log: 'operator.add' ensures we append to this list instead of overwriting it
    interaction_history: Annotated[list, operator.add]

    current_score: int  # Score (1-10) for the most recent answer
    difficulty_level: str  # "Easy", "Medium", or "Hard"

    questions_asked_count: int  # How many questions have been asked so far
    max_questions_limit: int  # When to stop the interview

    final_hiring_report: str  # The final output text
    is_interview_done: bool  # Flag to stop the app