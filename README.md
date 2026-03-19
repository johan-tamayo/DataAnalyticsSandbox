# AIDO Experiment Sandbox

A language-based data science platform that allows users to analyze data through natural language interactions with an AI assistant.

## 📋 Project Overview

This project is a homework assignment for GenBio AI Full Stack Engineer position. It demonstrates the ability to build infrastructure and interfaces similar to what would be needed for running experiments on AIDO (AI-Driven Digital Organism).

### What This Platform Does

- **Upload Data**: Users can upload CSV, TSV, or XLSX files
- **Chat Interface**: Natural language queries for data analysis
- **Code Generation**: LLM generates Python code to analyze data
- **Safe Execution**: Code runs in isolated sandbox environment
- **Interactive Plots**: Generate interactive visualizations
- **Versioning**: Save and restore analysis states
- **Iterative Analysis**: Refine and build upon previous results

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      FRONTEND                           │
│                   (React/Next.js)                       │
│  • Chat interface                                       │
│  • File upload                                          │
│  • Interactive plots                                    │
│  • Version management UI                                │
└───────────────────────┬─────────────────────────────────┘
                        │
                   HTTP/WebSocket
                        │
┌───────────────────────▼─────────────────────────────────┐
│                   BACKEND (FastAPI)                     │
│                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ File        │  │ LLM          │  │ Code         │  │
│  │ Management  │  │ Service      │  │ Execution    │  │
│  └─────────────┘  └──────────────┘  └──────────────┘  │
│                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ Plot        │  │ Versioning   │  │ Session      │  │
│  │ Service     │  │ Service      │  │ Management   │  │
│  └─────────────┘  └──────────────┘  └──────────────┘  │
└───────────────────────┬─────────────────────────────────┘
                        │
         ┌──────────────┴───────────────┐
         │                              │
    ┌────▼─────┐                  ┌────▼──────┐
    │ Database │                  │  Storage  │
    │(PostgreSQL)                 │ (S3/Local)│
    └──────────┘                  └───────────┘
```

## 🚀 Current Status

### ✅ Completed
- [x] Backend FastAPI project structure
- [x] Virtual environment setup
- [x] Dependencies installed
- [x] Health check endpoint
- [x] Configuration management
- [x] Test suite setup
- [x] Development scripts

### 🔄 In Progress
- [ ] Database setup (PostgreSQL)
- [ ] File upload endpoints
- [ ] LLM integration (OpenAI/Claude)
- [ ] Code execution sandbox (Docker/E2B)
- [ ] Session management
- [ ] Versioning system

### 📅 Planned
- [ ] Frontend (React/Next.js)
- [ ] Interactive plotting (Plotly.js)
- [ ] WebSocket real-time updates
- [ ] User authentication
- [ ] Export/sharing features
- [ ] Docker containerization
- [ ] Deployment

## 📁 Project Structure

```
AIDOExperimentSandbox/
├── backend/                 # FastAPI backend (✅ COMPLETE)
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── config.py       # Settings
│   │   └── main.py         # FastAPI app
│   ├── tests/              # Test suite
│   ├── venv/               # Virtual environment
│   └── requirements.txt
│
├── frontend/               # React/Next.js (TODO)
│   └── (to be created)
│
├── docker/                 # Docker configs (TODO)
│   └── (to be created)
│
└── README.md              # This file
```

## 🛠️ Technology Stack

### Backend (Current)
- **FastAPI** - Web framework
- **Uvicorn** - ASGI server
- **Pydantic** - Data validation
- **pytest** - Testing

### Planned Additions
- **PostgreSQL** - Database
- **Redis** - Caching & sessions
- **Docker** - Containerization
- **OpenAI/Claude API** - LLM integration
- **Pandas, NumPy** - Data processing
- **Plotly** - Visualization

### Frontend (Planned)
- **React/Next.js** - UI framework
- **TailwindCSS** - Styling
- **Plotly.js** - Interactive charts
- **WebSockets** - Real-time updates

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- pip or Poetry

### Setup Backend

1. Navigate to backend directory:
```powershell
cd backend
```

2. Run setup script:
```powershell
.\setup.ps1
```

Or manually:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

3. Start the server:
```powershell
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

4. Visit API documentation:
- Swagger UI: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/health

### Run Tests
```powershell
cd backend
.\venv\Scripts\Activate.ps1
pytest
```

## 📖 Documentation

- [Backend Setup Guide](backend/SETUP_COMPLETE.md)
- [Backend README](backend/README.md)
- [Requirements Document](../requirements.pdf)

## 🎯 Key Features to Implement

### 1. File Management
- Upload CSV/TSV/XLSX files
- Parse and validate data
- Store file metadata
- Multiple files per session

### 2. LLM Code Generation
- Integrate OpenAI/Claude API
- Generate Python code from user queries
- Context-aware code generation
- Error handling and retry logic

### 3. Code Execution Sandbox
- Isolated execution environment
- Timeout and resource limits
- Capture stdout/stderr
- Handle errors gracefully

### 4. Interactive Plotting
- Generate Plotly/Matplotlib visualizations
- Return interactive HTML plots
- Support multiple plot types
- Zoom, pan, hover interactions

### 5. Versioning System
- Save analysis checkpoints
- Restore previous states
- Compare versions
- Branch and merge workflows

### 6. Chat Interface
- Real-time messaging
- Code display
- Plot rendering
- File management UI

## 🔐 Security Considerations

- Sandbox code execution (no network, limited filesystem)
- Input validation and sanitization
- Rate limiting on API calls
- Authentication and authorization
- Secure file storage
- Environment variable management

## 📊 Example User Flow

```
1. User uploads: sales_data.csv
2. User: "Show me revenue trends over time"
   → LLM generates pandas + plotly code
   → Code executes in sandbox
   → Interactive line chart displayed
3. User: "Save this as 'Revenue Analysis v1'"
   → Version created
4. User: "Now filter for Q4 only"
   → Modified code generated
   → New plot displayed
5. User: "Go back to Revenue Analysis v1"
   → Previous state restored
```

## 🤝 Contributing

This is a homework assignment project, but the structure follows best practices:

- Follow PEP 8 style guide
- Write tests for new features
- Use type hints
- Document functions and classes
- Keep commits atomic and descriptive

## 📝 License

This project is for educational/demonstration purposes.

## 📧 Contact

For questions about this project, refer to the requirements document.

---

**Status**: Backend initialized ✅ | Frontend pending 🔄 | Integration pending ⏭️
