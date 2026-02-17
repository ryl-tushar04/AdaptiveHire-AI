from langgraph.graph import StateGraph, END
from state import InterviewState
from agents import (
    run_resume_parser,
    run_question_generator,
    run_answer_evaluator,
    run_final_reporter
)


def build_interview_graph():
    """
    Constructs the workflow graph.
    Flow: Parser -> Generator -> (Human Loop in UI) -> Evaluator -> (Loop or Report)
    """
    workflow = StateGraph(InterviewState)

    # 1. Define the Nodes
    workflow.add_node("resume_parser", run_resume_parser)
    workflow.add_node("question_generator", run_question_generator)
    workflow.add_node("answer_evaluator", run_answer_evaluator)
    workflow.add_node("final_reporter", run_final_reporter)

    # 2. Define the Entry Point
    workflow.set_entry_point("resume_parser")

    # 3. Define the Edge
    workflow.add_edge("resume_parser", "question_generator")

    return workflow