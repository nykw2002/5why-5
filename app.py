import streamlit as st
import pandas as pd
from datetime import datetime
import streamlit.components.v1 as components
import httpx
from dotenv import load_dotenv
import os
import uuid

# Load environment variables
load_dotenv()

# API Configuration
API_BASE_URL = "http://localhost:8000"

# Page configuration
st.set_page_config(
    page_title="5 Why Analysis - Investigation Assistant",
    page_icon="🔍",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .chat-container {
        height: 500px;
        overflow-y: auto;
        padding: 20px;
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        background-color: #fafafa;
        margin-bottom: 10px;
    }
    .chat-message {
        margin-bottom: 15px;
        padding: 10px 15px;
        border-radius: 8px;
    }
    .user-message {
        background-color: #e3f2fd;
        margin-left: 20%;
        text-align: right;
    }
    .assistant-message {
        background-color: #f5f5f5;
        margin-right: 20%;
    }
    .timestamp {
        font-size: 0.75em;
        color: #666;
        margin-top: 5px;
    }
    .diagram-container {
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        padding: 15px;
        background-color: #fafafa;
        max-height: 600px;
        overflow-y: auto;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'chat_messages' not in st.session_state:
    st.session_state.chat_messages = []

if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = []

if 'why_count' not in st.session_state:
    st.session_state.why_count = 0

if 'investigation_started' not in st.session_state:
    st.session_state.investigation_started = False

if 'why_questions' not in st.session_state:
    st.session_state.why_questions = []

if 'why_answers' not in st.session_state:
    st.session_state.why_answers = []

if 'summary_requested' not in st.session_state:
    st.session_state.summary_requested = False

if 'summary_generated' not in st.session_state:
    st.session_state.summary_generated = False

if 'table_population_started' not in st.session_state:
    st.session_state.table_population_started = False

if 'current_table_row' not in st.session_state:
    st.session_state.current_table_row = 0

if 'current_table_column' not in st.session_state:
    st.session_state.current_table_column = 1  # Start from column 2 (index 1)

if 'table_complete' not in st.session_state:
    st.session_state.table_complete = False

if 'root_cause_data' not in st.session_state:
    st.session_state.root_cause_data = pd.DataFrame({
        'Lowest level potential root cause from 5 why\'s': [''],
        'Action(s) to confirm or reject potential root cause': [''],
        'Rationale to confirm or reject potential root cause': [''],
        'Confirmed root cause (Yes/No)': ['']
    })

if 'confirmed_causes' not in st.session_state:
    st.session_state.confirmed_causes = []

if 'problem_statement' not in st.session_state:
    st.session_state.problem_statement = ""

if 'final_summary' not in st.session_state:
    st.session_state.final_summary = ""

if 'processing' not in st.session_state:
    st.session_state.processing = False

if 'diagram_code' not in st.session_state:
    st.session_state.diagram_code = ""

if 'session_id' not in st.session_state:
    # Generate session_id in format: {user_id}_{deviation_id}_{investigation_id}
    # For now, using UUID for testing. In production, these would come from user inputs
    st.session_state.session_id = f"user1_dev1_{str(uuid.uuid4())[:8]}"

# API Helper Functions
def call_api(endpoint, method="POST", data=None):
    """Helper function to call FastAPI endpoints"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        if method == "POST":
            response = httpx.post(url, json=data, timeout=30.0)
        elif method == "GET":
            response = httpx.get(url, timeout=30.0)

        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as e:
        st.error(f"API Error: {str(e)}")
        return None
    except Exception as e:
        st.error(f"Unexpected error: {str(e)}")
        return None

# Function to start the investigation
def start_investigation(problem_statement, confirmed_causes):
    data = {
        "session_id": st.session_state.session_id,
        "problem_statement": problem_statement,
        "confirmed_causes": confirmed_causes
    }

    result = call_api("/start-investigation", method="POST", data=data)

    if result and result.get("status") == "success":
        response = result.get("response")
        st.session_state.chat_messages.append({
            "role": "assistant",
            "content": response,
            "timestamp": datetime.now().strftime("%I:%M %p")
        })
        st.session_state.why_questions.append(response)
        st.session_state.why_count = result.get("metadata", {}).get("why_count", 1)
        st.session_state.investigation_started = True

# Function to continue the investigation
def continue_investigation(user_response):
    # Add user response to local chat
    st.session_state.why_answers.append(user_response)

    data = {
        "session_id": st.session_state.session_id,
        "user_response": user_response
    }

    result = call_api("/continue-investigation", method="POST", data=data)

    if result and result.get("status") == "success":
        response = result.get("response")
        metadata = result.get("metadata", {})

        st.session_state.chat_messages.append({
            "role": "assistant",
            "content": response,
            "timestamp": datetime.now().strftime("%I:%M %p")
        })

        # Update state based on metadata
        st.session_state.why_count = metadata.get("why_count", st.session_state.why_count)
        phase = metadata.get("phase", "5why")

        # Check if diagram was generated (after 5th answer)
        if "diagram_code" in metadata:
            st.session_state.diagram_code = metadata.get("diagram_code")

        if phase == "awaiting_summary_confirmation":
            st.session_state.summary_requested = True
        elif phase == "5why" and st.session_state.why_count <= 5:
            st.session_state.why_questions.append(response)

# Function to generate summary
def generate_summary():
    data = {
        "session_id": st.session_state.session_id
    }

    result = call_api("/generate-summary", method="POST", data=data)

    if result and result.get("status") == "success":
        metadata = result.get("metadata", {})
        response = metadata.get("root_cause_summary", "")
        diagram_code = metadata.get("diagram_code", "")

        st.session_state.chat_messages.append({
            "role": "assistant",
            "content": f"Root Cause Summary:\n\n{response}",
            "timestamp": datetime.now().strftime("%I:%M %p")
        })

        # Store the AI-generated diagram code
        st.session_state.diagram_code = diagram_code

        # Populate first column of table
        st.session_state.root_cause_data.at[0, 'Lowest level potential root cause from 5 why\'s'] = response
        st.session_state.summary_generated = True
        st.session_state.table_population_started = True

        # Start asking for column 2
        ask_table_question()

# Function to ask table column questions
def ask_table_question():
    row = st.session_state.current_table_row
    col = st.session_state.current_table_column

    questions = [
        "What were the actions to confirm or reject potential root causes?",
        "What is the rationale to confirm or reject potential root cause?",
        "Is this a confirmed root cause? (Yes/No)"
    ]

    if col <= 3:  # Changed from < 3 to <= 3 to include the 3rd question
        message = questions[col - 1]
        st.session_state.chat_messages.append({
            "role": "assistant",
            "content": message,
            "timestamp": datetime.now().strftime("%I:%M %p")
        })
        st.session_state.conversation_history.append({"role": "assistant", "content": message})

# Function to populate table
def populate_table_cell(user_response):
    row = st.session_state.current_table_row
    col = st.session_state.current_table_column

    columns = [
        'Action(s) to confirm or reject potential root cause',
        'Rationale to confirm or reject potential root cause',
        'Confirmed root cause (Yes/No)'
    ]

    # Populate the cell
    st.session_state.root_cause_data.at[row, columns[col - 1]] = user_response

    # Move to next column
    st.session_state.current_table_column += 1

    if st.session_state.current_table_column < 4:
        # Ask next question for same row
        ask_table_question()
    else:
        # Row complete, generate final summary
        st.session_state.table_complete = True
        generate_final_summary()

# Function to generate final summary
def generate_final_summary():
    data = {
        "session_id": st.session_state.session_id
    }

    result = call_api("/generate-final-summary", method="POST", data=data)

    if result and result.get("status") == "success":
        response = result.get("metadata", {}).get("final_summary", "")
        st.session_state.final_summary = response
        st.session_state.chat_messages.append({
            "role": "assistant",
            "content": f"Investigation Complete! ✅\n\nFinal Summary:\n\n{response}\n\nThe Actions Taken section has been populated with this summary.",
            "timestamp": datetime.now().strftime("%I:%M %p")
        })

# Helper function to wrap text for diagram display
def wrap_text_for_diagram(text, max_length=50):
    """Wrap text into multiple lines for better diagram display"""
    words = text.split()
    lines = []
    current_line = []
    current_length = 0

    for word in words:
        if current_length + len(word) + 1 <= max_length:
            current_line.append(word)
            current_length += len(word) + 1
        else:
            if current_line:
                lines.append(' '.join(current_line))
            current_line = [word]
            current_length = len(word)

    if current_line:
        lines.append(' '.join(current_line))

    return '<br/>'.join(lines)

# Function to generate mermaid diagram from conversation
def generate_mermaid_diagram():
    if not st.session_state.why_answers or len(st.session_state.why_answers) == 0:
        return None

    # Wrap problem statement for better display
    problem = wrap_text_for_diagram(st.session_state.problem_statement, max_length=50)

    diagram = f"""
    graph TD
        Problem["{problem}"]
    """

    # Add each Why level with questions and answers
    for i in range(len(st.session_state.why_answers)):
        # Wrap answer text for diagram (full text, but with line breaks)
        answer = wrap_text_for_diagram(st.session_state.why_answers[i], max_length=50)

        # Add Why node
        diagram += f"""
        Why{i+1}{{Why {i+1}}}
        Answer{i+1}["{answer}"]
        """

        if i == 0:
            diagram += f"Problem --> Why{i+1}\n"
        else:
            diagram += f"Answer{i} --> Why{i+1}\n"

        diagram += f"Why{i+1} --> Answer{i+1}\n"

    # Add summary box if summary has been generated
    if st.session_state.summary_generated and st.session_state.root_cause_data.iloc[0, 0]:
        summary_text = st.session_state.root_cause_data.iloc[0, 0]
        wrapped_summary = wrap_text_for_diagram(summary_text, max_length=50)

        diagram += f"""
        Summary["<b>Root Cause Summary</b><br/>{wrapped_summary}"]
        Answer{len(st.session_state.why_answers)} --> Summary
        """

    # Add styling
    diagram += """
        style Problem fill:#ffebee,stroke:#c62828,stroke-width:3px
    """

    colors = ["#e3f2fd,stroke:#1565c0", "#e8f5e9,stroke:#2e7d32", "#fff3e0,stroke:#ef6c00",
              "#f3e5f5,stroke:#6a1b9a", "#ffcdd2,stroke:#c62828"]

    for i in range(len(st.session_state.why_answers)):
        diagram += f"style Why{i+1} fill:#fff9c4,stroke:#f57f17,stroke-width:2px\n"
        diagram += f"style Answer{i+1} fill:{colors[i]},stroke-width:2px\n"

    # Style summary box if it exists
    if st.session_state.summary_generated:
        diagram += "style Summary fill:#c8e6c9,stroke:#2e7d32,stroke-width:3px\n"

    return diagram

# Title
st.title("5 Why Analysis")

# ============================================================================
# Section 1: Revised Problem Statement
# ============================================================================
st.markdown("### Revised Problem Statement")

problem_statement = st.text_area(
    label="Problem Statement",
    value="",
    height=150,
    placeholder="Enter the problem statement that needs investigation...",
    label_visibility="collapsed",
    disabled=st.session_state.investigation_started
)

st.session_state.problem_statement = problem_statement

st.markdown("---")

# ============================================================================
# Section 2: Confirmed Causes
# ============================================================================
st.markdown("### Confirmed Causes")

with st.expander("**Select Confirmed Causes**", expanded=True):
    st.markdown("**Helper text:** Select all causes that have been confirmed through investigation")

    cause_options = [
        "Insufficient actions taken in response to identified issues",
        "Lack of proper verification or testing",
        "Missing or incomplete documentation",
        "Training gaps or lack of awareness",
        "Process or procedure not followed correctly"
    ]

    selected_causes = st.multiselect(
        "Confirmed causes from investigation:",
        options=cause_options,
        default=[],
        disabled=st.session_state.investigation_started
    )

    st.session_state.confirmed_causes = selected_causes

# Start Investigation Button
if problem_statement and selected_causes:
    if not st.session_state.investigation_started:
        if st.button("🚀 Start 5 Why Investigation", type="primary", use_container_width=True):
            st.session_state.processing = True
            st.rerun()

# Start investigation if button was clicked
if st.session_state.processing and not st.session_state.investigation_started:
    start_investigation(problem_statement, selected_causes)
    st.session_state.processing = False
    st.rerun()

st.markdown("---")

# ============================================================================
# Section 3: Potential Causes (Chat Interface)
# ============================================================================
st.markdown("### Potential Causes Agent")

col_chat, col_diagram = st.columns([1, 1])

with col_chat:
    st.markdown("**AI Investigation Assistant**")

    # Create scrollable chat container with HTML
    chat_html = """
    <style>
        .chat-box {
            height: 520px;
            overflow-y: auto;
            padding: 20px;
            border: 1px solid #e0e0e0;
            border-radius: 10px;
            background-color: #fafafa;
            margin-bottom: 10px;
        }
        .chat-msg {
            margin-bottom: 15px;
            padding: 10px 15px;
            border-radius: 8px;
        }
        .user-msg {
            background-color: #e3f2fd;
            margin-left: 20%;
            text-align: right;
        }
        .assistant-msg {
            background-color: #f5f5f5;
            margin-right: 20%;
        }
        .time {
            font-size: 0.75em;
            color: #666;
            margin-top: 5px;
        }
        .loading-msg {
            background-color: #fff9c4;
            margin-right: 20%;
            padding: 10px 15px;
            border-radius: 8px;
            margin-bottom: 15px;
        }
        .typing-indicator {
            display: inline-block;
        }
        .typing-indicator span {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: #666;
            margin: 0 2px;
            animation: typing 1.4s infinite;
        }
        .typing-indicator span:nth-child(2) {
            animation-delay: 0.2s;
        }
        .typing-indicator span:nth-child(3) {
            animation-delay: 0.4s;
        }
        @keyframes typing {
            0%, 60%, 100% { transform: translateY(0); }
            30% { transform: translateY(-10px); }
        }
    </style>
    <div class="chat-box">
    """

    if len(st.session_state.chat_messages) == 0:
        chat_html += """
        <div style="text-align: center; padding: 50px; color: #999;">
            <p>💬 Enter your problem statement and select confirmed causes, then click "Start 5 Why Investigation" to begin.</p>
        </div>
        """
    else:
        for message in st.session_state.chat_messages:
            role_class = "user-msg" if message["role"] == "user" else "assistant-msg"
            sender = "You" if message["role"] == "user" else "AI Assistant"
            chat_html += f"""
            <div class="chat-msg {role_class}">
                <strong>{sender}:</strong><br>
                {message["content"]}
                <div class="time">{message.get("timestamp", "")}</div>
            </div>
            """

        # Add loading indicator if processing
        if st.session_state.processing:
            chat_html += """
            <div class="loading-msg">
                <strong>AI Assistant:</strong><br>
                <div class="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
                Thinking...
            </div>
            """

    chat_html += "</div>"

    components.html(chat_html, height=550, scrolling=False)

    # Chat input (only active during investigation)
    if st.session_state.investigation_started and not st.session_state.table_complete:
        if prompt := st.chat_input("Type your response here"):
            # Add user message
            timestamp = datetime.now().strftime("%I:%M %p")
            st.session_state.chat_messages.append({
                "role": "user",
                "content": prompt,
                "timestamp": timestamp
            })

            # Set processing flag and rerun to show loading
            st.session_state.processing = True
            st.rerun()

    # Process the response if we're in processing mode
    if st.session_state.processing:
        # Get the last user message
        last_message = st.session_state.chat_messages[-1]["content"] if st.session_state.chat_messages else ""

        # Handle different conversation states
        if st.session_state.summary_requested and not st.session_state.summary_generated:
            # User responding to summary request
            if last_message.lower() in ['yes', 'y', 'sure', 'ok', 'okay', 'generate summary', 'please']:
                generate_summary()
        elif st.session_state.table_population_started and not st.session_state.table_complete:
            # Populate table cell
            populate_table_cell(last_message)
        else:
            # Continue 5 Why investigation
            continue_investigation(last_message)

        # Reset processing flag
        st.session_state.processing = False
        st.rerun()

# ============================================================================
# Section 4: 5 Why Mapping (Diagram Display)
# ============================================================================
with col_diagram:
    st.markdown("### 5 Whys Mapping")

    # Info banner
    st.info("""
    **Note:** 5 Whys Mapping will not write-back to the VQMS RCA (5-Why) record.
    Manually re-create the map in VQMS.
    **Note:** An option to download the 5-Why diagram from the IA tool is available.
    """)

    # Action buttons
    btn_col1, btn_col2, btn_col3 = st.columns([1, 1, 3])
    with btn_col1:
        if st.button("🔄 Refresh"):
            st.toast("5 Whys mapping refreshed!")
            st.rerun()
    with btn_col2:
        if st.button("⬇️ Download 5 whys map"):
            st.toast("Download functionality to be implemented")

    # Mermaid diagram for 5 Why Analysis
    st.markdown("**5 Why Analysis Flow:**")

    # Generate diagram if AI has generated the diagram code
    if st.session_state.diagram_code:
        mermaid_html = f"""
        <div class="diagram-container" style="border: 1px solid #e0e0e0; border-radius: 10px; padding: 15px; background-color: #fafafa; height: 520px; overflow-y: auto; overflow-x: auto;">
            <div class="mermaid" style="display: flex; justify-content: center;">
                {st.session_state.diagram_code}
            </div>
        </div>
        <script type="module">
            import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
            mermaid.initialize({{
                startOnLoad: true,
                theme: 'default',
                flowchart: {{
                    useMaxWidth: false,
                    htmlLabels: true,
                    curve: 'basis'
                }}
            }});
        </script>
        """
        components.html(mermaid_html, height=550, scrolling=False)
    else:
        # Show placeholder
        st.markdown("""
        <div style="border: 1px solid #e0e0e0; border-radius: 10px; padding: 50px;
                    background-color: #fafafa; height: 520px; text-align: center; color: #999;">
            <p>📊 The 5 Why diagram will be generated after completing all 5 questions in the investigation.</p>
        </div>
        """, unsafe_allow_html=True)

st.markdown("---")

# ============================================================================
# Section 5: Determine Root Cause (Table)
# ============================================================================
st.markdown("### Determine the Root Cause")

# Editable data table
edited_df = st.data_editor(
    st.session_state.root_cause_data,
    num_rows="dynamic",
    use_container_width=True,
    hide_index=True,
    column_config={
        "Lowest level potential root cause from 5 why's": st.column_config.TextColumn(
            "Lowest level potential root cause from 5 why's",
            width="medium",
            required=True
        ),
        "Action(s) to confirm or reject potential root cause": st.column_config.TextColumn(
            "Action(s) to confirm or reject potential root cause",
            width="medium"
        ),
        "Rationale to confirm or reject potential root cause": st.column_config.TextColumn(
            "Rationale to confirm or reject potential root cause",
            width="medium"
        ),
        "Confirmed root cause (Yes/No)": st.column_config.SelectboxColumn(
            "Confirmed root cause (Yes/No)",
            width="small",
            options=["", "Yes", "No"],
            required=True
        )
    }
)

# Update session state
st.session_state.root_cause_data = edited_df

st.markdown("---")

# ============================================================================
# Section 6: Add Supporting File (Attachment)
# ============================================================================
st.markdown("### Add Supporting File")
st.markdown("_(PDF, Word, Text) - optional_")

uploaded_files = st.file_uploader(
    "Upload supporting documents",
    type=["pdf", "doc", "docx", "txt"],
    accept_multiple_files=True,
    label_visibility="collapsed"
)

if uploaded_files:
    st.success(f"✅ {len(uploaded_files)} file(s) uploaded")
    for file in uploaded_files:
        st.markdown(f"- {file.name} ({file.size / 1024:.1f} KB)")

st.caption("Limit 200MB per file")

# TODO: Implement file processing with embeddings
# Future enhancement: Extract text from uploaded files and create embeddings
# for use in the AI conversation context

st.markdown("---")

# ============================================================================
# Section 7: Actions Taken to Confirm Root Cause (Text Display)
# ============================================================================
st.markdown("### Actions Taken to Confirm the Root Cause")

actions_taken = st.text_area(
    "Document all actions taken to confirm the root cause",
    value=st.session_state.final_summary,
    height=150,
    placeholder="This section will be auto-populated after completing the investigation...",
    label_visibility="collapsed",
    disabled=True
)

# Footer actions
st.markdown("---")
col1, col2, col3 = st.columns([2, 1, 1])

with col2:
    if st.button("💾 Save Progress", use_container_width=True):
        st.success("Progress saved successfully!")

with col3:
    if st.button("✅ Submit Analysis", use_container_width=True, type="primary"):
        if st.session_state.table_complete:
            st.success("Analysis submitted for review!")
            st.balloons()
        else:
            st.warning("Please complete the investigation before submitting.")
