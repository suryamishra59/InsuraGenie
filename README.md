# InsuraGenie

A simple AI assistant for insurance claims and policies, built with Flask and React.

## 🚀 Quick Start

### Local Development
```bash
git clone <repo-url>
cd InsuraGenie
cp .env.template .env
# Edit .env with your OpenAI API key
docker-compose up --build
# Visit http://localhost:3000
```

### Deploy to AWS EC2
1. Set GitHub secrets (see [DEPLOYMENT.md](DEPLOYMENT.md))
2. Push to `main` branch
3. Access at `http://your-ec2-ip:3000`

## 📋 Features

- 🔐 **User Authentication** (JWT-based)
- 💬 **AI Chat Assistant** (OpenAI powered)
- 📄 **Claims Submission** 
- 📊 **Policy Dashboard**
- 📎 **Document Upload**
- 📱 **Responsive Design**

## 🏗 Simple Architecture

```
Frontend (React)  ←→  Backend (Flask)  ←→  OpenAI API
     ↓                      ↓
Port 3000              Port 5000
                           ↓
                    Redis (Sessions)
```

## � Tech Stack

**Backend**: Flask, OpenAI, Redis, JWT
**Frontend**: React, Axios
**Deploy**: Docker, GitHub Actions, AWS EC2

## 📖 Documentation

- **[Development Guide](DEVELOPMENT.md)** - Local setup
- **[Deployment Guide](DEPLOYMENT.md)** - AWS deployment

## 🔧 Environment Setup

Required environment variables:
```bash
OPENAI_API_KEY=your_key
JWT_SECRET_KEY=your_secret  
FLASK_SECRET_KEY=your_secret
```

## 🆘 Quick Help

```bash
# View logs
docker-compose logs -f

# Restart services  
docker-compose restart

# Health check
curl http://localhost:5000/api/health
```

## 📝 API Endpoints

- `POST /api/auth/login` - Login
- `POST /api/chat` - Chat with AI  
- `POST /api/claims` - Submit claim
- `GET /api/health` - Health check

Simple, focused, and ready to deploy! 🎉
