@echo off
echo Starting 5 Why Analysis Application...
echo.
echo Starting AI Agent API on port 8000...
start cmd /k "python -m uvicorn ai_agent:app --reload --port 8000"
timeout /t 3
echo.
echo Starting Streamlit UI on port 8501...
start cmd /k "streamlit run app.py"
echo.
echo Both services started!
echo AI Agent API: http://localhost:8000
echo Streamlit UI: http://localhost:8501
echo.
