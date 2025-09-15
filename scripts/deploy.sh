#!/bin/bash
set -e

echo "Deploying InsuraGenie..."

DEPLOY_DIR="/opt/insuragenie"
cd $DEPLOY_DIR

if [ -d "current" ]; then
    sudo rm -rf backup || true
    sudo mv current backup || true
fi

mkdir current
cd current
tar -xzf /tmp/deploy.tar.gz
sudo chown -R $USER:$USER .

if [ ! -f .env ]; then
    echo "Creating environment file..."
    touch .env
fi

sudo docker-compose down || true
sudo docker-compose up -d --build

echo "Waiting for 30s..."
sleep 30

if curl -f http://localhost:5000/api/health > /dev/null 2>&1; then
    echo "Backend is healthy"
else
    echo "Backend health check failed"
    sudo docker-compose logs backend
fi

rm -f /tmp/deploy.tar.gz
sudo rm -rf ../backup || true

echo "Deployment completed!"
