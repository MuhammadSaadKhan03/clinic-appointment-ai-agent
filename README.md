# clinic-appointment-ai-agent
Clinic Appointment AI Agent

An AI-powered receptionist agent that helps patients find doctors, check availability, and book appointments through natural conversation. Built with Groq's LLM API, using tool calling to bridge the AI with a real backend of doctor schedules.

## What it does

A patient can chat with the agent in plain English:

- *"I need a cardiologist"* → agent finds matching doctors and shows their availability
- *"Is Dr. Sarah free on the 20th?"* → agent filters that doctor's slots to that date
- *"Book me for 9 AM, my name is Ali Khan"* → agent creates the booking and persists it to disk

The agent decides on its own which of three tools to call based on the conversation context — no hardcoded flow.

## Tech Stack

- **Python 3.12+**
- **Groq API** (`openai/gpt-oss-120b`) for LLM inference and tool calling
- **Pydantic** for validating arguments the AI passes to tools (guards against hallucinated/malformed inputs)
- **Object-Oriented design** — `Doctor` and `Clinic` classes with encapsulated state
- **JSON file storage** for persistent clinic data

## Key Features

- **Multi-tool routing** — AI chooses between `find_doctors_tool`, `check_availability_tool`, and `book_appointment_tool` based on user intent
- **Multi-turn conversation** with full context preservation across turns
- **Pydantic-guarded boundary** between the AI and the backend — invalid AI-generated arguments are caught before they reach real functions, returning clean error dicts instead of crashing
- **Encapsulated data** — doctor availability is protected; all modifications go through validated methods
- **Graceful error handling** — the chat loop survives failed tool calls, invalid inputs, and API errors without breaking the conversation

## Project Structure

clinic_agent/
├── clinic.py # Doctor + Clinic classes, tool functions, AI chat loop
├── clinic.json # Persistent doctor data
├── .env # GROQ_API_KEY (not committed)
├── .gitignore
├── requirements.txt
└── README.md


## Setup

```bash
# Clone the repo
git clone https://github.com/MuhammadSaadKhan03/clinic-appointment-ai-agent.git
cd clinic-appointment-ai-agent

# Create a virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Add your Groq API key
echo "GROQ_API_KEY=your_key_here" > .env

# Run the agent
python clinic.py
```

## Example Conversation

You: hello
AI: Hello! How can I assist you today?

You: which doctors do you have?
AI: Could you let me know which specialty you're looking for?

You: dermatologist
AI: We have Dr. Imran Malik available. His slots are:
- 2026-08-20 13:00
- 2026-08-20 14:00
- 2026-08-21 11:00
Would you like to book one?

You: 13:00 please, my name is Shaikh Sahab
AI: Appointment confirmed:
- Patient: Shaikh Sahab
- Doctor: Dr. Imran Malik
- Date & Time: 2026-08-20 13:00


## What I Learned Building This

- How LLM tool calling actually works under the hood — describing functions via JSON Schema, letting the model decide when to invoke them, executing them in your own code, and feeding results back
- Where Pydantic genuinely earns its place — validating the boundary between untrusted AI-generated inputs and clean internal logic
- OOP design decisions: what should be a class, what should be a method, what should stay a standalone function
- Error handling as data (returning error dicts) vs raising exceptions — and when each is appropriate at each layer

## Future Improvements

- Add a `list_bookings(patient_name)` tool so patients can see their existing appointments
- Wrap the agent behind a FastAPI endpoint for real service deployment
- Add date/time validation with the `datetime` module beyond regex checks
- Handle appointment cancellation and rescheduling