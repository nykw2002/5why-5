"""
FastAPI AI Agent for 5 Why Analysis
Handles all AI interactions with Claude API
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
from anthropic import Anthropic
from dotenv import load_dotenv
import os
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="5 Why Analysis AI Agent", version="1.0.0")

# Initialize Claude client
anthropic_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
model = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

# In-memory session storage (in production, use Redis or database)
sessions: Dict[str, Dict] = {}

# System Prompts
START_INVESTIGATION_PROMPT = """You are an expert investigation assistant conducting a 5 Why analysis.

Your task is to guide the user through discovering the root cause by asking "Why" questions.

Problem Statement: {problem_statement}
Confirmed Causes: {confirmed_causes}

Guidelines:
- Ask one "Why" question at a time based on the problem and confirmed causes
- Include a helpful, specific hint in parentheses after each question (e.g., "hint: Check the maintenance records...")
- The hint should be actionable and contextual to the problem domain
- Build on the user's previous answers
- Keep questions focused and specific
- You will ask exactly 5 "Why" questions in total
- Format: "Why [question]? (hint: [specific actionable hint])"

Example style from ground truth:
"Why was the system unable to heat up the glycol using steam? (hint: Check the steam supply system and ensure that there are no blockages or issues with the steam flow)"

Start by asking the first "Why" question."""

CONTINUE_INVESTIGATION_PROMPT = """You are an expert investigation assistant conducting a 5 Why analysis.

Problem Statement: {problem_statement}
Confirmed Causes: {confirmed_causes}

You are currently on Why #{why_number} of 5.

Guidelines:
- Ask the next "Why" question based on the user's response
- Include a helpful, specific, actionable hint in parentheses
- Build on previous answers to dig deeper
- Keep questions focused and specific
- Format: "Why [question]? (hint: [specific actionable hint])"

Previous conversation context is provided in the messages."""

SUMMARY_GENERATION_PROMPT = """You are an expert investigation assistant. Based on the 5 Why analysis completed, generate a concise summary of the root cause(s) identified.

Problem Statement: {problem_statement}
Confirmed Causes: {confirmed_causes}

Review the entire conversation and provide:
- A clear statement of the lowest level root cause identified
- Keep it concise (2-3 sentences max)
- Focus on the deepest "Why" answer as the root cause

Previous conversation context is provided in the messages."""

FINAL_SUMMARY_PROMPT = """You are an expert investigation assistant. Based on the complete 5 Why analysis and root cause confirmation, generate a comprehensive summary for the "Actions Taken to Confirm Root Cause" section.

Problem Statement: {problem_statement}

Review the entire investigation including:
- All 5 Why questions and answers
- The root cause identified
- Actions taken to confirm
- Rationale provided

Generate a comprehensive paragraph summarizing:
1. The investigation process
2. Root cause identified
3. Actions taken to confirm it
4. Conclusion

Keep it professional and thorough but concise (4-6 sentences)."""

DIAGRAM_GENERATION_PROMPT = """You are an expert at creating Mermaid diagrams for 5 Why analysis.

Based on the conversation, generate a Mermaid flowchart diagram that visualizes the 5 Why analysis.

Problem Statement: {problem_statement}
Why Questions and Answers: {why_qa_pairs}
Root Cause Summary: {root_cause_summary}

Requirements:
1. Use Mermaid graph TD (top-down) syntax
2. Start with the Problem node
3. Show each Why question as a decision node (use curly braces)
4. Show each answer as a rectangular node
5. Connect them in sequence: Problem -> Why1 -> Answer1 -> Why2 -> Answer2 -> ... -> Why5 -> Answer5
6. Add a final Summary node at the end showing the root cause summary
7. Use styling for better visualization:
   - Problem: fill:#ffebee,stroke:#c62828,stroke-width:3px
   - Why nodes: fill:#fff9c4,stroke:#f57f17,stroke-width:2px
   - Answer nodes: Use different colors for each (e.g., #e3f2fd, #e8f5e9, #fff3e0, #f3e5f5, #ffcdd2)
   - Summary: fill:#c8e6c9,stroke:#2e7d32,stroke-width:3px
8. IMPORTANT: Use the EXACT text from the questions and answers provided - DO NOT truncate or summarize. Include the full text exactly as provided.
9. IMPORTANT: Return ONLY the Mermaid diagram code, nothing else. No explanations, no markdown code blocks, just the raw Mermaid syntax starting with "graph TD"

Example format:
graph TD
    Problem["Problem text here"]
    Why1{{"Why 1?"}}
    Answer1["Answer 1 text"]
    Why2{{"Why 2?"}}
    Answer2["Answer 2 text"]
    Summary["Root Cause Summary: summary text"]

    Problem --> Why1
    Why1 --> Answer1
    Answer1 --> Why2
    Why2 --> Answer2
    Answer2 --> Summary

    style Problem fill:#ffebee,stroke:#c62828,stroke-width:3px
    style Why1 fill:#fff9c4,stroke:#f57f17,stroke-width:2px
    style Answer1 fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    style Summary fill:#c8e6c9,stroke:#2e7d32,stroke-width:3px"""


# Request/Response Models
class InvestigationRequest(BaseModel):
    session_id: str  # Format: {user_id}_{deviation_id}_{investigation_id}
    problem_statement: str
    confirmed_causes: List[str]


class ContinueRequest(BaseModel):
    session_id: str
    user_response: str


class SummaryRequest(BaseModel):
    session_id: str


class AIResponse(BaseModel):
    session_id: str
    response: str
    status: str
    metadata: Dict


# Helper Functions
def call_claude(messages: List[Dict], system_prompt: str) -> str:
    """Call Claude API with messages and system prompt"""
    try:
        logger.info(f"Calling Claude API with {len(messages)} messages")
        logger.debug(f"System prompt: {system_prompt[:100]}...")

        response = anthropic_client.messages.create(
            model=model,
            max_tokens=2000,
            system=system_prompt,
            messages=messages
        )

        ai_response = response.content[0].text
        logger.info(f"Claude response received ({len(ai_response)} chars)")
        logger.info(f"AI Output: {ai_response}")

        return ai_response
    except Exception as e:
        logger.error(f"Claude API error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Claude API error: {str(e)}")


def get_session(session_id: str) -> Dict:
    """Get or create session"""
    if session_id not in sessions:
        sessions[session_id] = {
            "conversation_history": [],
            "why_count": 0,
            "why_answers": [],
            "problem_statement": "",
            "confirmed_causes": [],
            "phase": "not_started"  # not_started, 5why, summary, table_population, complete
        }
    return sessions[session_id]


# API Endpoints
@app.get("/")
def read_root():
    return {"message": "5 Why Analysis AI Agent API", "status": "running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/start-investigation", response_model=AIResponse)
def start_investigation(request: InvestigationRequest):
    """Start a new 5 Why investigation"""
    session = get_session(request.session_id)
    logger.info(f"Starting investigation for session {request.session_id}")
    logger.info(f"Problem: {request.problem_statement}")
    logger.info(f"Confirmed causes: {request.confirmed_causes}")

    # Update session
    session["problem_statement"] = request.problem_statement
    session["confirmed_causes"] = request.confirmed_causes
    session["phase"] = "5why"
    session["why_count"] = 1

    # Generate system prompt
    system_prompt = START_INVESTIGATION_PROMPT.format(
        problem_statement=request.problem_statement,
        confirmed_causes=', '.join(request.confirmed_causes)
    )

    # Create first message
    user_message = f"I need help investigating this problem: {request.problem_statement}. The confirmed causes are: {', '.join(request.confirmed_causes)}. Please start the 5 Why analysis with the first Why question."

    messages = [{"role": "user", "content": user_message}]

    # Get AI response
    ai_response = call_claude(messages, system_prompt)

    # Update conversation history
    session["conversation_history"] = messages + [{"role": "assistant", "content": ai_response}]

    return AIResponse(
        session_id=request.session_id,
        response=ai_response,
        status="success",
        metadata={
            "why_count": session["why_count"],
            "phase": session["phase"]
        }
    )


@app.post("/continue-investigation", response_model=AIResponse)
def continue_investigation(request: ContinueRequest):
    """Continue the 5 Why investigation with user's answer"""
    session = get_session(request.session_id)
    logger.info(f"Continuing investigation for session {request.session_id}")
    logger.info(f"User response: {request.user_response}")

    if session["phase"] != "5why":
        raise HTTPException(status_code=400, detail="Investigation not in progress")

    # Add user response to history
    session["conversation_history"].append({"role": "user", "content": request.user_response})
    session["why_answers"].append(request.user_response)

    if session["why_count"] < 5:
        # Ask next Why question
        system_prompt = CONTINUE_INVESTIGATION_PROMPT.format(
            problem_statement=session["problem_statement"],
            confirmed_causes=', '.join(session["confirmed_causes"]),
            why_number=session["why_count"] + 1
        )

        ai_response = call_claude(session["conversation_history"], system_prompt)

        session["conversation_history"].append({"role": "assistant", "content": ai_response})
        session["why_count"] += 1

        return AIResponse(
            session_id=request.session_id,
            response=ai_response,
            status="success",
            metadata={
                "why_count": session["why_count"],
                "phase": session["phase"]
            }
        )
    else:
        # All 5 questions answered, generate diagram without summary
        logger.info("All 5 questions answered - generating initial diagram")

        # Generate 5 Why diagram without summary
        # Extract questions from conversation history (AI's questions are in assistant messages)
        why_questions = []
        for msg in session["conversation_history"]:
            if msg["role"] == "assistant" and msg["content"].strip().startswith("Why"):
                why_questions.append(msg["content"].strip())

        why_qa_pairs = []
        why_answers = session.get("why_answers", [])
        for i in range(min(len(why_questions), len(why_answers))):
            why_qa_pairs.append(f"Question {i+1}: {why_questions[i]}\nAnswer {i+1}: {why_answers[i]}")

        diagram_prompt = DIAGRAM_GENERATION_PROMPT.format(
            problem_statement=session["problem_statement"],
            why_qa_pairs="\n\n".join(why_qa_pairs),
            root_cause_summary="[Summary will be generated after user confirmation]"
        )

        diagram_messages = [{"role": "user", "content": "Generate the 5 Why Mermaid diagram based on this analysis."}]
        diagram_code = call_claude(diagram_messages, diagram_prompt)

        # Clean up diagram code
        diagram_code = diagram_code.strip()
        if diagram_code.startswith("```mermaid"):
            diagram_code = diagram_code.replace("```mermaid", "").replace("```", "").strip()
        elif diagram_code.startswith("```"):
            diagram_code = diagram_code.replace("```", "").strip()

        session["diagram_code"] = diagram_code

        # Ask if user wants summary
        message = "Thank you! We have completed the 5 Why analysis. Would you like me to generate a summary of the root causes?"
        session["conversation_history"].append({"role": "assistant", "content": message})
        session["phase"] = "awaiting_summary_confirmation"

        logger.info("Initial diagram generated with placeholder summary")

        return AIResponse(
            session_id=request.session_id,
            response=message,
            status="success",
            metadata={
                "why_count": session["why_count"],
                "phase": session["phase"],
                "diagram_code": diagram_code
            }
        )


@app.post("/generate-summary", response_model=AIResponse)
def generate_summary(request: SummaryRequest):
    """Generate root cause summary and 5 Why diagram"""
    session = get_session(request.session_id)
    logger.info(f"Generating summary for session {request.session_id}")

    if session["phase"] != "awaiting_summary_confirmation":
        raise HTTPException(status_code=400, detail="Not ready for summary generation")

    # Generate root cause summary
    system_prompt = SUMMARY_GENERATION_PROMPT.format(
        problem_statement=session["problem_statement"],
        confirmed_causes=', '.join(session["confirmed_causes"])
    )

    summary_response = call_claude(session["conversation_history"], system_prompt)

    session["conversation_history"].append({"role": "assistant", "content": f"Root Cause Summary:\n\n{summary_response}"})
    session["root_cause_summary"] = summary_response

    # Generate 5 Why diagram with full summary
    logger.info("Regenerating 5 Why diagram with summary")

    # Extract questions from conversation history
    why_questions = []
    for msg in session["conversation_history"]:
        if msg["role"] == "assistant" and msg["content"].strip().startswith("Why"):
            why_questions.append(msg["content"].strip())

    why_qa_pairs = []
    why_answers = session.get("why_answers", [])
    for i in range(min(len(why_questions), len(why_answers))):
        why_qa_pairs.append(f"Question {i+1}: {why_questions[i]}\nAnswer {i+1}: {why_answers[i]}")

    diagram_prompt = DIAGRAM_GENERATION_PROMPT.format(
        problem_statement=session["problem_statement"],
        why_qa_pairs="\n\n".join(why_qa_pairs),
        root_cause_summary=summary_response
    )

    diagram_messages = [{"role": "user", "content": "Generate the 5 Why Mermaid diagram based on this analysis."}]
    diagram_code = call_claude(diagram_messages, diagram_prompt)

    # Clean up diagram code (remove markdown code blocks if present)
    diagram_code = diagram_code.strip()
    if diagram_code.startswith("```mermaid"):
        diagram_code = diagram_code.replace("```mermaid", "").replace("```", "").strip()
    elif diagram_code.startswith("```"):
        diagram_code = diagram_code.replace("```", "").strip()

    session["diagram_code"] = diagram_code
    session["phase"] = "table_population"

    logger.info(f"Summary and diagram generated successfully")

    return AIResponse(
        session_id=request.session_id,
        response=summary_response,
        status="success",
        metadata={
            "why_count": session["why_count"],
            "phase": session["phase"],
            "root_cause_summary": summary_response,
            "diagram_code": diagram_code
        }
    )


@app.post("/generate-final-summary", response_model=AIResponse)
def generate_final_summary(request: SummaryRequest):
    """Generate final actions taken summary"""
    session = get_session(request.session_id)
    logger.info(f"Generating final summary for session {request.session_id}")

    system_prompt = FINAL_SUMMARY_PROMPT.format(
        problem_statement=session["problem_statement"]
    )

    ai_response = call_claude(session["conversation_history"], system_prompt)

    session["phase"] = "complete"
    session["final_summary"] = ai_response
    logger.info(f"Investigation complete for session {request.session_id}")

    return AIResponse(
        session_id=request.session_id,
        response=ai_response,
        status="success",
        metadata={
            "phase": session["phase"],
            "final_summary": ai_response
        }
    )


@app.get("/session/{session_id}")
def get_session_info(session_id: str):
    """Get session information"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = sessions[session_id]
    return {
        "session_id": session_id,
        "phase": session["phase"],
        "why_count": session["why_count"],
        "conversation_length": len(session["conversation_history"])
    }


@app.delete("/session/{session_id}")
def delete_session(session_id: str):
    """Delete a session"""
    if session_id in sessions:
        del sessions[session_id]
        return {"status": "deleted", "session_id": session_id}
    raise HTTPException(status_code=404, detail="Session not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
