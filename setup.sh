#!/bin/bash

# Setup script for DeFi Hack Forensics Toolkit

echo "🚀 Setting up DeFi Hack Forensics Toolkit..."

# Check Python version
python_version=$(python3 --version 2>&1 | grep -oE '[0-9]+\.[0-9]+')
required_version="3.8"

# Convert versions to comparable integers (e.g., 3.8 -> 38, 3.11 -> 311)
python_version_int=$(echo $python_version | sed 's/\.//g')
required_version_int=38

if [ "$python_version_int" -lt "$required_version_int" ]; then
    echo "❌ Error: Python 3.8 or higher is required (found $python_version)"
    exit 1
fi

echo "✓ Python version: $python_version"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "Installing dependencies..."
pip install -r requirements.txt

# Create necessary directories
echo "Creating directories..."
mkdir -p reports
mkdir -p data
mkdir -p logs

# Copy environment file
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your API keys!"
fi

# Make CLI executable
chmod +x cli.py

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and add your API keys:"
echo "   - Etherscan API key"
echo "   - BSCScan API key"
echo "   - Polygonscan API key"
echo ""
echo "2. Activate the virtual environment:"
echo "   source venv/bin/activate"
echo ""
echo "3. Run your first analysis:"
echo "   python cli.py trace --tx 0x123... --chain eth"
echo ""
echo "4. Check examples directory for more usage examples"
