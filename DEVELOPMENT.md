# Simple InsuraGenie Development Setup

Quick and easy development setup for InsuraGenie.

## Prerequisites

- Python 3.9+
- Node.js 16+
- Docker and Docker Compose

## Quick Start

### 1. Clone and Setup

```bash
git clone <your-repo-url>
cd InsuraGenie

# Copy environment template
cp .env.template .env

# Edit .env with your GROQ API key
# GROQ_API_KEY=your_key_here
```

### 2. Run with Docker (Recommended)

```bash
# Start all services
docker-compose up --build

# Access the app
# Frontend: http://localhost:3000
# Backend: http://localhost:5000
```

### 3. Local Development (Alternative)

#### Backend
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start Redis
docker run -d -p 6379:6379 redis:alpine

# Run backend
python run.py
```

#### Frontend
```bash
cd frontend
npm install
npm start
```

## Project Structure

```
InsuraGenie/
├── app/                    # Backend Flask app
├── frontend/              # React frontend  
├── docker-compose.yml    # Docker orchestration
├── requirements.txt      # Python deps
└── .env                 # Environment vars
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register
- `POST /api/auth/login` - Login

### Chat & Claims
- `POST /api/chat` - Chat with AI
- `POST /api/claims` - Submit claim
- `GET /api/health` - Health check

## Environment Variables

Required:
```bash
GROQ_API_KEY=your_GROQ_api_key
JWT_SECRET_KEY=your_jwt_secret
FLASK_SECRET_KEY=your_flask_secret
```

## Debugging

### View Logs
```bash
# Docker logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Local logs
tail -f logs/app.log
```

### API Testing
```bash
curl http://localhost:5000/api/health
```

That's it! Simple development setup. 🚀
