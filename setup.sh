#!/bin/bash
set -e  # Exit on error

echo "=================================================="
echo "  Bored Email - Intelligent Email Digest System"
echo "=================================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.8"

if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)" 2>/dev/null; then
    echo "❌ Error: Python 3.8 or higher is required"
    echo "   Current version: $python_version"
    exit 1
fi

echo "✓ Python $python_version detected"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ -d "venv" ]; then
    echo "⚠ Virtual environment already exists. Skipping..."
else
    python3 -m venv venv
    echo "✓ Virtual environment created"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1
echo "✓ pip upgraded"
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env configuration file..."
    cp .env.example .env
    echo "✓ .env file created from template"
    echo ""
    echo "⚠ IMPORTANT: Please edit .env file with your credentials:"
    echo "   - Gmail user and app password"
    echo "   - OpenAI API key"
    echo "   - Team recipient emails"
    echo ""
else
    echo "⚠ .env file already exists. Skipping..."
    echo ""
fi

# Final instructions
echo "=================================================="
echo "  Setup Complete!"
echo "=================================================="
echo ""
echo "Next steps:"
echo "1. Edit .env file with your credentials:"
echo "   nano .env"
echo ""
echo "2. Test the application:"
echo "   python main.py --run-once --period morning"
echo ""
echo "3. Start the scheduler:"
echo "   python main.py"
echo ""
echo "For Gmail API setup, see README.md"
echo ""
echo "Need help? Open an issue at:"
echo "https://github.com/thetruesammyjay/bored-email/issues"
echo ""