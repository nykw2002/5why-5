# 5 Why Analysis - Architecture & Flow Documentation

## Overview

This application implements a 5 Why Analysis investigation assistant using a microservices architecture with AI-powered guidance through Claude API.

## System Architecture

```mermaid
graph TB
    User[User Browser]
    UI[Streamlit UI<br/>Port 8501]
    API[FastAPI AI Agent<br/>Port 8000]
    Claude[Claude API<br/>Sonnet 4]

    User -->|Interacts| UI
    UI -->|HTTP Requests| API
    API -->|AI Queries| Claude
    Claude -->|Responses| API
    API -->|JSON Response| UI
    UI -->|Display| User

    style UI fill:#e3f2fd
    style API fill:#fff9c4
    style Claude fill:#f3e5f5
```

## 5 Why Methodology

The 5 Why technique is a problem-solving method that involves asking "Why?" five times to drill down to the root cause of a problem.

**Example:**
1. **Why** did the machine stop? → Circuit overload
2. **Why** did the circuit overload? → Insufficient lubrication
3. **Why** was there insufficient lubrication? → Pump not working properly
4. **Why** wasn't the pump working? → Shaft worn out
5. **Why** was the shaft worn out? → No maintenance schedule
   - **Root Cause:** Lack of preventive maintenance

## AI Agent Conversation Flow

```mermaid
stateDiagram-v2
    [*] --> NotStarted

    NotStarted --> 5Why: Start Investigation
    note right of NotStarted
        Input: Problem Statement
        + Confirmed Causes
    end note

    5Why --> Why1: AI asks Why 1
    Why1 --> Why2: User answers
    Why2 --> Why3: User answers
    Why3 --> Why4: User answers
    Why4 --> Why5: User answers
    Why5 --> AwaitingSummary: User answers

    note right of 5Why
        Phase: 5why
        Why count: 1-5
        Each question includes
        contextual hints
    end note

    AwaitingSummary --> SummaryGen: User confirms
    note right of AwaitingSummary
        Phase: awaiting_summary_confirmation
        AI asks if user wants summary
    end note

    SummaryGen --> TablePop: Generate Root Cause Summary

    TablePop --> Question2: Ask column 2
    Question2 --> Question3: User answers
    Question3 --> Question4: Ask column 3
    Question4 --> FinalSummary: User answers then ask column 4

    note right of TablePop
        Phase: table_population
        Column 1: Root cause summary
        Column 2: Actions taken
        Column 3: Rationale
        Column 4: Confirmed Yes/No
    end note

    FinalSummary --> Complete: Generate final summary

    Complete --> [*]

    note right of Complete
        Phase: complete
        All data populated
        Ready for submission
    end note
```

## API Interaction Flow

```mermaid
sequenceDiagram
    participant UI as Streamlit UI
    participant API as FastAPI Agent
    participant Session as Session Store
    participant Claude as Claude API

    Note over UI,Claude: Phase 1: Start Investigation

    UI->>API: POST /start-investigation<br/>{session_id, problem, causes}
    API->>Session: Create/Get Session
    API->>Claude: System Prompt + User Message
    Claude-->>API: Why Question #1 (with hint)
    API->>Session: Store conversation
    API-->>UI: {response, why_count: 1, phase: "5why"}
    UI->>UI: Display AI question

    Note over UI,Claude: Phase 2: Continue 5 Why (x4)

    loop For each answer (2-5)
        UI->>API: POST /continue-investigation<br/>{session_id, user_response}
        API->>Session: Append to conversation
        API->>Claude: Continue prompt + history
        Claude-->>API: Next Why Question
        API->>Session: Update state
        API-->>UI: {response, why_count, phase}
    end

    Note over UI,Claude: Phase 3: Summary Request

    UI->>API: POST /continue-investigation<br/>(5th answer)
    API-->>UI: "Generate summary?" message<br/>phase: "awaiting_summary_confirmation"

    UI->>API: POST /generate-summary<br/>{session_id}
    API->>Claude: Summary generation prompt
    Claude-->>API: Root Cause Summary
    API->>Session: Store summary
    API-->>UI: {root_cause_summary, phase: "table_population"}

    Note over UI,Claude: Phase 4: Table Population

    loop For each column (2-4)
        UI->>UI: Ask table question
        UI->>API: POST /continue-investigation<br/>(user answer)
        API->>Session: Store in table data
    end

    Note over UI,Claude: Phase 5: Final Summary

    UI->>API: POST /generate-final-summary<br/>{session_id}
    API->>Claude: Final summary prompt
    Claude-->>API: Actions taken summary
    API->>Session: Mark complete
    API-->>UI: {final_summary, phase: "complete"}
    UI->>UI: Display completion + balloons 🎉
```

## Session Management

### Session ID Format
```
{user_id}_{deviation_id}_{investigation_id}
```

Example: `user1_dev1_a1b2c3d4`

### Session State

```javascript
{
  "conversation_history": [],      // Full Claude message history
  "why_count": 0,                  // Current question number (0-5)
  "why_answers": [],               // User's answers to Why questions
  "problem_statement": "",         // Original problem
  "confirmed_causes": [],          // Pre-confirmed causes
  "phase": "not_started",          // Current phase (see below)
  "root_cause_summary": "",        // Generated summary
  "final_summary": ""              // Final actions summary
}
```

### Phase Transitions

1. **not_started** → Initial state
2. **5why** → Asking Why questions (1-5)
3. **awaiting_summary_confirmation** → Waiting for user to confirm summary generation
4. **table_population** → Collecting table data (actions, rationale, confirmation)
5. **complete** → Investigation finished

## Data Flow

```mermaid
graph LR
    A[Problem Statement] --> B[Confirmed Causes]
    B --> C[5 Why Questions]
    C --> D[User Answers]
    D --> E[Root Cause Summary]
    E --> F[Table: Actions]
    F --> G[Table: Rationale]
    G --> H[Table: Confirmed Y/N]
    H --> I[Final Summary]
    I --> J[5 Why Diagram]

    style A fill:#ffebee
    style E fill:#e8f5e9
    style I fill:#e3f2fd
    style J fill:#fff3e0
```

## Key Features

### 1. Contextual Hints
Each Why question includes a specific, actionable hint:
```
"Why was the system unable to heat up the glycol using steam?
(hint: Check the steam supply system and ensure that there
are no blockages or issues with the steam flow)"
```

### 2. Conversation Memory
The AI agent maintains full conversation history to:
- Build on previous answers
- Dig deeper with each question
- Generate comprehensive summaries

### 3. Automatic Table Population
After 5 Why analysis, the system:
1. Generates root cause summary (column 1)
2. Asks for confirmation actions (column 2)
3. Asks for rationale (column 3)
4. Asks for yes/no confirmation (column 4)

### 4. Visual Diagram Generation
Mermaid flowchart automatically generated showing:
- Problem statement
- Each Why question
- Each answer
- Root cause summary box

## API Endpoints Reference

| Endpoint | Method | Purpose | Input | Output |
|----------|--------|---------|-------|--------|
| `/` | GET | Health check | - | Status message |
| `/start-investigation` | POST | Begin 5 Why | session_id, problem, causes | First Why question |
| `/continue-investigation` | POST | Process answer | session_id, user_response | Next question/action |
| `/generate-summary` | POST | Create summary | session_id | Root cause summary |
| `/generate-final-summary` | POST | Final summary | session_id | Actions summary |
| `/session/{id}` | GET | Session info | session_id | Session metadata |
| `/session/{id}` | DELETE | Clean up | session_id | Confirmation |

## Error Handling

The system handles:
- API connection failures (graceful degradation)
- Invalid session IDs (404 errors)
- Phase mismatches (400 errors)
- Claude API errors (500 errors with user feedback)

## Future Enhancements

1. **Persistent Storage**: Replace in-memory sessions with Redis/PostgreSQL
2. **User Authentication**: Add multi-user support with proper auth
3. **File Embeddings**: Process uploaded documents for context
4. **Export Functionality**: Download diagrams and reports
5. **VQMS Integration**: Direct connection to quality management system
