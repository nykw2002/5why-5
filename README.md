# 5 Why Analysis - Investigation Assistant

A Streamlit application for conducting 5 Why Analysis investigations with an AI-powered assistant using Claude API.

## Features

1. **Revised Problem Statement** - View and edit the problem statement with contributing factors
2. **Confirmed Causes** - Select and manage confirmed causes through dropdown interface
3. **Potential Causes Agent** - Chat with Claude AI assistant to explore potential causes through 5 Why questioning
4. **5 Why Mapping** - Automatically generate visual Mermaid diagram after completing 5 questions
5. **Determine Root Cause** - Document findings in editable table format
6. **Add Supporting Files** - Upload PDF, Word, or text documents as evidence (embeddings feature coming soon)
7. **Actions Taken** - Record all confirmation actions

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create a `.env` file in the root directory and add your Claude API key:
```bash
ANTHROPIC_API_KEY=your_actual_api_key_here
CLAUDE_MODEL=claude-sonnet-4-20250514
```

## Running the Application

### Option 1: Using the startup script (Windows)

```bash
start.bat
```

This will automatically start both services:
- AI Agent API on `http://localhost:8000`
- Streamlit UI on `http://localhost:8501`

### Option 2: Manual startup

In separate terminal windows:

**Terminal 1 - Start AI Agent API:**
```bash
python -m uvicorn ai_agent:app --reload --port 8000
```

**Terminal 2 - Start Streamlit UI:**
```bash
streamlit run app.py
```

The application will open in your default browser at `http://localhost:8501`

## Usage

1. **Edit Problem Statement**: Update the problem description and contributing factors
2. **Select Confirmed Causes**: Use the dropdown to select all confirmed causes
3. **Chat with AI**: Use the chat interface to explore potential causes
4. **View 5 Why Mapping**: Review the visual representation of your analysis
5. **Fill Root Cause Table**: Document your findings in the editable table
6. **Upload Files**: Add supporting documentation (max 200MB per file)
7. **Document Actions**: Record all actions taken to confirm the root cause
8. **Save/Submit**: Use the buttons at the bottom to save progress or submit

## Architecture

The application uses a microservices architecture with two main components:

1. **AI Agent Service** (FastAPI) - Handles all Claude API interactions and session management
2. **Streamlit UI** - Provides the user interface and visualization

Session IDs follow the format: `{user_id}_{deviation_id}_{investigation_id}`

**For detailed architecture, flow diagrams, and technical documentation, see [ARCHITECTURE.md](ARCHITECTURE.md)**

## File Structure

- `app.py` - Main Streamlit application (UI layer)
- `ai_agent.py` - FastAPI service for AI interactions (includes system prompts)
- `requirements.txt` - Python dependencies
- `start.bat` - Windows startup script for both services
- `.env` - Environment variables (API keys)
- `README.md` - Documentation
- `ARCHITECTURE.md` - Detailed architecture & flow diagrams

## API Endpoints

The AI Agent service provides the following REST endpoints:

- `GET /` - Health check
- `POST /start-investigation` - Begin a new 5 Why investigation
- `POST /continue-investigation` - Continue with user's answer
- `POST /generate-summary` - Generate root cause summary + Mermaid diagram
- `POST /generate-final-summary` - Generate final actions summary
- `GET /session/{session_id}` - Get session information
- `DELETE /session/{session_id}` - Delete a session

**Note:** All AI outputs are logged to the terminal for debugging and monitoring.

## Future Enhancements

- Export functionality for 5 Why diagrams
- Integration with VQMS system
- Advanced visualization options
- Persistent data storage (Redis/Database)
- File embeddings for supporting documents
- Multi-user authentication
