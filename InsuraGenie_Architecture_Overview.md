# InsuraGenie System Architecture Overview

## Architecture Diagram for Draw.io

**System Overview**: InsuraGenie is a full-stack AI-powered insurance assistant application with React frontend, Flask backend, JSON database, and AI/LLM integration.

---

### **Frontend Layer (React.js)**
```
┌─────────────────────────────────────────────────────────────┐
│                     FRONTEND (React.js)                     │
├─────────────────────────────────────────────────────────────┤
│  Pages/Routes:                                              │
│  • LoginPage (/login)                                       │
│  • DashboardPage (/dashboard) [Protected Route]            │
│  • NotFoundPage (404)                                       │
│                                                             │
│  Components:                                                │
│  • Header (Navigation + Logout)                            │
│  • Sidebar (Session Management)                            │
│  • ChatInterface (Main Chat UI)                            │
│  • PrivateRoute (Auth Guard)                              │
│                                                             │
│  State Management:                                          │
│  • AuthContext (User Authentication)                       │
│  • AuthProvider (Auth State Management)                    │
│                                                             │
│  Services:                                                  │
│  • api.js (Centralized API Service)                       │
│  • JWT Token Management                                    │
│                                                             │
│  Routing:                                                   │
│  • React Router v6                                         │
│  • Route Protection with PrivateRoute                      │
└─────────────────────────────────────────────────────────────┘
```

### **Backend Layer (Flask)**
```
┌─────────────────────────────────────────────────────────────┐
│                    BACKEND (Flask)                          │
├─────────────────────────────────────────────────────────────┤
│  Core App (app/__init__.py):                               │
│  • Flask App Factory                                       │
│  • CORS Configuration                                      │
│  • JWT Manager                                             │
│  • Blueprint Registration                                  │
│                                                             │
│  API Blueprints:                                           │
│  • auth.py - Authentication endpoints                      │
│    - POST /auth/register                                   │
│    - POST /auth/login                                      │
│    - POST /auth/logout                                     │
│    - GET /auth/me                                          │
│                                                             │
│  • chat.py - Chat & AI endpoints                          │
│    - POST /api/chat (Main AI Chat)                        │
│    - POST /api/sessions (Session Management)              │
│    - GET /api/sessions                                     │
│    - DELETE /api/sessions/:id                             │
│    - GET /api/conversations/:session_id                   │
│    - POST /api/query-documents                            │
│                                                             │
│  • documents.py - Document Management                      │
│    - POST /api/documents/upload                           │
│    - GET /api/documents                                    │
│    - DELETE /api/documents/:id                            │
│                                                             │
│  Configuration:                                             │
│  • Environment Variables (.env)                            │
│  • JWT Secret Management                                   │
│  • API Keys (Groq)                                        │
│  • Upload Settings                                         │
└─────────────────────────────────────────────────────────────┘
```

### **AI/LLM Layer (LangChain + Groq)**
```
┌─────────────────────────────────────────────────────────────┐
│                   AI/LLM PROCESSING                         │
├─────────────────────────────────────────────────────────────┤
│  LangChain Framework:                                       │
│  • ReAct Agent Architecture                                │
│  • Tool-based Function Calls                              │
│  • Prompt Templates                                        │
│  • Agent Executor with Error Handling                     │
│                                                             │
│  LLM Provider:                                             │
│  • Groq API (llama-3.1-8b-instant)                       │
│  • ChatGroq Integration                                    │
│  • Temperature=0 for Consistency                          │
│                                                             │
│  Query Classification System:                              │
│  • GREETING - Simple greetings                            │
│  • INSURANCE_QUERY - Insurance-related questions          │
│  • OFF_TOPIC - Non-insurance queries                      │
│  • TOOLS_NEEDED vs DIRECT_RESPONSE classification         │
│                                                             │
│  Agent Tools (tools.py):                                  │
│  • get_policy_info(customer_id)                          │
│  • get_policy_by_id(policy_id)                           │
│  • submit_claim(policy_id, customer_id, type, desc, amt)  │
│  • get_claim_status(claim_id)                            │
│  • get_customer_claims(customer_id)                       │
│  • get_customer_info(customer_id)                         │
│                                                             │
│  Response Processing:                                       │
│  • Intelligent query routing                              │
│  • Context-aware responses                                │
│  • Error handling and fallbacks                           │
└─────────────────────────────────────────────────────────────┘
```

### **Document Processing & Vector Store**
```
┌─────────────────────────────────────────────────────────────┐
│                 DOCUMENT PROCESSING                         │
├─────────────────────────────────────────────────────────────┤
│  PDF Processing:                                            │
│  • PyPDF2 for text extraction                             │
│  • File upload handling (16MB limit)                      │
│  • Secure filename processing                             │
│                                                             │
│  Vector Embeddings:                                         │
│  • SentenceTransformer (all-MiniLM-L6-v2)                │
│  • Text chunk embedding generation                        │
│  • Similarity search capabilities                         │
│                                                             │
│  ChromaDB Vector Store:                                    │
│  • Persistent client (./chroma_db)                        │
│  • Document collection storage                            │
│  • Similarity-based retrieval                             │
│  • Metadata tracking                                       │
│                                                             │
│  Integration:                                              │
│  • Upload → Extract → Embed → Store                       │
│  • Query → Embed → Search → Retrieve                      │
│  • Document-aware chat responses                          │
└─────────────────────────────────────────────────────────────┘
```

### **Database Layer (JSON)**
```
┌─────────────────────────────────────────────────────────────┐
│                   DATABASE (JSON)                          │
├─────────────────────────────────────────────────────────────┤
│  Primary Database:                                          │
│  • database.json (Single file JSON DB)                    │
│  • JSON-based ORM (json_db.py)                           │
│  • ACID-like operations                                   │
│                                                             │
│  Data Models (models.py):                                  │
│  • User - Authentication & Profile                        │
│    - id, username, email, password_hash                   │
│    - profile (first_name, last_name, phone, etc.)        │
│                                                             │
│  • Session - Chat Sessions                                │
│    - id, user_id, session_token, created_at              │
│    - last_activity, is_active                            │
│                                                             │
│  • Policy - Insurance Policies                           │
│    - policy_id, customer_id, type, status                │
│    - premium, coverage_amount, start/end_date            │
│                                                             │
│  • Claim - Insurance Claims                              │
│    - claim_id, policy_id, customer_id                    │
│    - type, status, amount_claimed/approved               │
│    - filed_date, processed_date                          │
│                                                             │
│  • ConversationHistory - Chat Logs                       │
│    - session_id, user_query, ai_response                │
│    - timestamp, response_time                            │
│                                                             │
│  • LLMLog - AI Usage Tracking                            │
│    - request/response payloads                           │
│    - model_used, tokens, cost                           │
│    - response_time, success/error                        │
│                                                             │
│  • Document - File Management                            │
│    - filename, file_hash, upload_date                   │
│    - user_id, status, content_preview                   │
└─────────────────────────────────────────────────────────────┘
```

### **Security & Authentication**
```
┌─────────────────────────────────────────────────────────────┐
│                 SECURITY LAYER                             │
├─────────────────────────────────────────────────────────────┤
│  Authentication:                                            │
│  • JWT (JSON Web Tokens)                                  │
│  • Bearer token authorization                             │
│  • 24-hour token expiration                               │
│  • Secure password hashing (Werkzeug)                     │
│                                                             │
│  Authorization:                                            │
│  • Protected routes with @jwt_required                    │
│  • User session validation                                │
│  • Resource ownership verification                        │
│                                                             │
│  CORS Configuration:                                        │
│  • Frontend origin allowlisting                          │
│  • Credentials support                                    │
│  • Method and header restrictions                        │
│                                                             │
│  Input Validation:                                         │
│  • File upload restrictions                              │
│  • Request data validation                               │
│  • SQL injection prevention (JSON DB)                    │
└─────────────────────────────────────────────────────────────┘
```

### **Logging & Monitoring**
```
┌─────────────────────────────────────────────────────────────┐
│               LOGGING & MONITORING                         │
├─────────────────────────────────────────────────────────────┤
│  Logging System (logging_config.py):                       │
│  • Structured logging with timestamps                     │
│  • Multiple log levels (INFO, WARNING, ERROR)            │
│  • File-based log storage                                │
│  • Request/response tracking                              │
│                                                             │
│  Monitoring Points:                                         │
│  • Authentication events                                  │
│  • Chat interactions                                      │
│  • Database operations                                    │
│  • AI/LLM usage and performance                          │
│  • Document operations                                    │
│  • Error tracking and debugging                          │
│                                                             │
│  Health Endpoints:                                         │
│  • GET /health - System status                           │
│  • Database connection testing                           │
│  • Service availability checks                           │
└─────────────────────────────────────────────────────────────┘
```

### **Deployment & Configuration**
```
┌─────────────────────────────────────────────────────────────┐
│               DEPLOYMENT SETUP                             │
├─────────────────────────────────────────────────────────────┤
│  Environment Configuration:                                 │
│  • .env file for secrets                                  │
│  • GROQ_API_KEY for AI services                          │
│  • JWT_SECRET_KEY for authentication                      │
│                                                             │
│  Dependencies (requirements.txt):                          │
│  • Flask ecosystem (Flask, Flask-CORS, Flask-JWT)        │
│  • AI/ML libraries (langchain, groq, transformers)       │
│  • Document processing (PyPDF2, chromadb)                │
│  • Utilities (python-dotenv, Werkzeug)                   │
│                                                             │
│  File Structure:                                           │
│  • /app - Backend application code                       │
│  • /frontend - React application                         │
│  • /uploads - File upload storage                        │
│  • /chroma_db - Vector database                          │
│  • /logs - Application logs                              │
│  • /instance - Runtime data                              │
│                                                             │
│  Runtime:                                                  │
│  • Python Flask development server                       │
│  • React development server (npm start)                  │
│  • JSON file-based persistence                           │
└─────────────────────────────────────────────────────────────┘
```

---

## **Data Flow Architecture**

### **User Authentication Flow**
```
User Login → Frontend (LoginPage) → API (/auth/login) → Database (User lookup) 
→ JWT Generation → Token Storage → Redirect to Dashboard
```

### **Chat Interaction Flow**
```
User Query → ChatInterface → API (/api/chat) → Query Classification 
→ [Direct Response | Agent Processing] → LLM (Groq) → Tools (if needed) 
→ Database Operations → Response → ConversationHistory → Frontend Display
```

### **Document Upload Flow**
```
File Selection → Upload API (/api/documents/upload) → PDF Processing (PyPDF2) 
→ Text Extraction → Embedding Generation → ChromaDB Storage → Database Record
```

### **Session Management Flow**
```
New Chat → Session Creation → Database Storage → Session Selection 
→ History Retrieval → Conversation Display → Session Deletion
```

---

## **Technology Stack Summary**

**Frontend**: React.js, React Router, Context API, Axios
**Backend**: Python Flask, Flask-CORS, Flask-JWT-Extended
**Database**: JSON file-based storage with custom ORM
**AI/LLM**: LangChain, Groq API, ReAct Agent Pattern
**Vector Store**: ChromaDB with SentenceTransformers
**Document Processing**: PyPDF2, SentenceTransformers
**Authentication**: JWT with Bearer tokens
**Logging**: Python logging with structured output
**Development**: npm (frontend), pip (backend), dotenv configuration

---

## **Key Features & Capabilities**

1. **Multi-modal AI Assistant**: Text-based chat with document understanding
2. **Insurance Domain Expertise**: Specialized tools for policies, claims, customers
3. **Session Management**: Persistent chat sessions with history
4. **Document Intelligence**: PDF upload, processing, and querying
5. **Secure Authentication**: JWT-based user management
6. **Real-time Chat**: Instant AI responses with context awareness
7. **Responsive UI**: Mobile-friendly React interface
8. **Comprehensive Logging**: Full request/response tracking
9. **Error Handling**: Graceful degradation and user feedback
10. **Scalable Architecture**: Modular design for future enhancements

---

## **Integration Points & APIs**

- **Groq API**: LLM inference and chat completions
- **ChromaDB**: Vector similarity search and document retrieval  
- **SentenceTransformers**: Text embedding generation
- **React Router**: Frontend navigation and route protection
- **Flask-JWT**: Token-based API authentication
- **Flask-CORS**: Cross-origin request handling

This architecture provides a complete, production-ready AI assistant specifically designed for insurance industry use cases with modern web technologies and AI/ML integration.
