# Simple InsuraGenie Deployment Guide

A straightforward deployment setup for InsuraGenie using GitHub Actions and AWS EC2.

## Quick Setup

### 1. Set GitHub Secrets

In your repository: Settings → Secrets → Actions

```
EC2_HOST=your_ec2_public_ip
EC2_USER=ec2-user  
EC2_SSH_KEY=your_private_key_content
GROQ_API_KEY=your_GROQ_key
JWT_SECRET_KEY=your_jwt_secret
FLASK_SECRET_KEY=your_flask_secret
```

### 2. Launch EC2 Instance

- **Instance Type**: t3.medium or larger
- **OS**: Amazon Linux 2
- **Security Group**: Allow ports 22, 80, 3000, 5000

### 3. Deploy

Push to `main` branch - deployment happens automatically!

## What Gets Deployed

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   GitHub        │    │   EC2 Instance  │    │   Services      │
│   Actions       │──▶│   Docker        │    │   Backend:5000  │
│   (CI/CD)       │    │   Compose       │    │   Frontend:3000 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Running Services
- **Backend**: Flask API (port 5000)
- **Frontend**: React app (port 3000)  
- **Redis**: Session storage (port 6379)

## Access Your App

After deployment:
- **Application**: `http://your-ec2-ip:3000`
- **API**: `http://your-ec2-ip:5000/api`
- **Health Check**: `http://your-ec2-ip:5000/api/health`

## Manual Commands

```bash
# SSH into your instance
ssh -i your-key.pem ec2-user@your-ec2-ip

# View logs
cd /opt/insuragenie/current
sudo docker-compose logs -f

# Restart services  
sudo docker-compose restart

# Stop services
sudo docker-compose down

# Start services
sudo docker-compose up -d
```

## Environment Setup

The deployment creates a `.env` file with:
```bash
GROQ_API_KEY=your_key
JWT_SECRET_KEY=your_secret  
FLASK_SECRET_KEY=your_secret
FLASK_ENV=production
REDIS_URL=redis://redis:6379/0
```

## Troubleshooting

### Services not starting?
```bash
sudo docker-compose ps
sudo docker-compose logs
```

### Can't access the app?
- Check EC2 security group allows ports 3000, 5000
- Verify services are running: `curl http://localhost:5000/api/health`

### Need to redeploy?
Just push to `main` branch again, or SSH in and run:
```bash
cd /opt/insuragenie/current
sudo docker-compose down
sudo docker-compose up -d --build
```

That's it! Simple and straightforward deployment.

## Deployment Process

### Automatic Deployment (Recommended)

1. Push changes to `main` branch
2. GitHub Actions automatically:
   - Runs tests
   - Builds Docker images
   - Deploys to EC2
   - Restarts services
   - Runs health checks

### Manual Deployment

```bash
# On your local machine
git push origin main

# Or trigger manually in GitHub Actions UI
```

### Emergency Manual Deploy

```bash
# SSH into EC2 instance
ssh -i your-key.pem ec2-user@your-instance-ip

# Navigate to application directory
cd /opt/insuragenie

# Pull latest changes
git pull origin main

# Rebuild and restart services
docker-compose down
docker-compose up --build -d

# Check service status
docker-compose ps
docker-compose logs -f
```

## Monitoring and Logs

### View Application Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f nginx
```

### Monitoring Dashboards
- **Prometheus**: `http://your-ec2-ip:9090/`
- **Grafana**: `http://your-ec2-ip:3001/`

### Health Checks
```bash
# API health
curl http://your-ec2-ip/api/health

# Service status
docker-compose ps
```

## Environment Configuration

Copy `.env.template` to `.env` and configure:

```bash
cp .env.template .env
# Edit .env with your specific values
```

Key environment variables:
- `GROQ_API_KEY`: Your GROQ API key
- `JWT_SECRET_KEY`: JWT signing secret
- `FLASK_SECRET_KEY`: Flask session secret
- `REDIS_URL`: Redis connection string
- `DATABASE_URL`: Database connection (if using external DB)

## Scaling and Performance

### Vertical Scaling
- Upgrade EC2 instance type for more CPU/memory
- Recommended: t3.medium (2 vCPU, 4GB RAM) minimum

### Horizontal Scaling Preparation
The current setup can be extended for horizontal scaling:
- Load balancer in front of multiple EC2 instances
- External Redis cluster
- External database (RDS)
- Container orchestration (ECS/EKS)

### Performance Optimization
- Enable nginx compression
- Configure Redis persistence
- Set up CloudFront CDN
- Optimize Docker images

## Security Considerations

### Network Security
- Use security groups to restrict access
- Enable AWS CloudTrail for audit logging
- Consider VPC for network isolation

### Application Security
- JWT tokens with proper expiration
- HTTPS in production (add SSL certificate)
- Regular security updates via GitHub Actions
- Environment variables for secrets

### Monitoring Security
- Monitor failed login attempts
- Set up alerts for unusual activity
- Regular backup of application data

## Troubleshooting

### Common Issues

1. **Services not starting**
   ```bash
   docker-compose logs -f
   docker-compose ps
   ```

2. **API not accessible**
   - Check security group rules
   - Verify nginx configuration
   - Check backend service logs

3. **Database connection issues**
   - Verify Redis is running
   - Check network connectivity
   - Review environment variables

4. **GitHub Actions deployment fails**
   - Verify all secrets are set
   - Check SSH key format
   - Review deployment logs

### Emergency Recovery

```bash
# Stop all services
docker-compose down

# Remove containers and start fresh
docker-compose down -v
docker-compose up --build -d

# Check disk space
df -h

# Check memory usage
free -m
```
