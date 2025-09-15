#!/bin/bash

# Simple EC2 Setup Script for InsuraGenie

set -e

echo "Setting up InsuraGenie on EC2..."

# Update system
echo "Updating system..."
sudo yum update -y

# Install Docker
echo "Installing Docker..."
if ! command -v docker &> /dev/null; then
    sudo yum install -y docker
    sudo systemctl start docker
    sudo systemctl enable docker
    sudo usermod -aG docker ec2-user
    echo "Docker installed"
else
    echo "Docker already installed"
fi

# Install Docker Compose
echo "Installing Docker Compose..."
if ! command -v docker-compose &> /dev/null; then
    sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
    echo "Docker Compose installed"
else
    echo "Docker Compose already installed"
fi

# Install basic tools
echo "Installing basic tools..."
sudo yum install -y git curl wget

# Create application directory
echo "Creating application directory..."
sudo mkdir -p /opt/insuragenie
sudo chown ec2-user:ec2-user /opt/insuragenie

echo "Setup complete!"
