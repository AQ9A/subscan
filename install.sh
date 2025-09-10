#!/bin/bash

# SubScan Pro Installation Script
# This script installs all dependencies and sets up the application

echo "SubScan Pro - Installation Script"
echo "================================="
echo

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

# Check Python version
python_version=$(python3 --version 2>&1 | cut -d' ' -f2)
echo "Found Python version: $python_version"

# Check if pip is available
if ! command -v pip3 &> /dev/null; then
    echo "Error: pip3 is not installed. Please install pip3."
    exit 1
fi

echo "Found pip3: $(pip3 --version)"
echo

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "Error: Failed to create virtual environment"
        exit 1
    fi
    echo "Virtual environment created successfully"
else
    echo "Virtual environment already exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "Error: Failed to install Python dependencies"
    exit 1
fi

echo "Python dependencies installed successfully"
echo

# Check for optional external tools
echo "Checking for optional external tools..."
echo

tools_found=0
tools_total=5

# Check subfinder
if command -v subfinder &> /dev/null; then
    echo "✓ subfinder found: $(subfinder --version 2>&1 | head -n1)"
    ((tools_found++))
else
    echo "✗ subfinder not found (optional)"
fi

# Check assetfinder
if command -v assetfinder &> /dev/null; then
    echo "✓ assetfinder found"
    ((tools_found++))
else
    echo "✗ assetfinder not found (optional)"
fi

# Check amass
if command -v amass &> /dev/null; then
    echo "✓ amass found: $(amass version 2>&1 | head -n1)"
    ((tools_found++))
else
    echo "✗ amass not found (optional)"
fi

# Check findomain
if command -v findomain &> /dev/null; then
    echo "✓ findomain found: $(findomain --version 2>&1 | head -n1)"
    ((tools_found++))
else
    echo "✗ findomain not found (optional)"
fi

# Check github-subdomains
if command -v github-subdomains &> /dev/null; then
    echo "✓ github-subdomains found"
    ((tools_found++))
else
    echo "✗ github-subdomains not found (optional)"
fi

echo
echo "External tools: $tools_found/$tools_total found"
echo

# Create output directory
echo "Creating output directory..."
mkdir -p ~/SubScanPro/exports
echo "Output directory created: ~/SubScanPro/exports"
echo

# Test the application
echo "Testing application..."
python3 -c "
import sys
sys.path.append('.')
try:
    from subscan_pro import SubScanProMainWindow
    print('✓ Application imports successfully')
except Exception as e:
    print(f'✗ Application import failed: {e}')
    sys.exit(1)
"

if [ $? -eq 0 ]; then
    echo
    echo "Installation completed successfully!"
    echo
    echo "To run SubScan Pro:"
    echo "  ./run.sh"
    echo "  or"
    echo "  python3 subscan_pro.py"
    echo
    echo "To run the demo:"
    echo "  python3 demo.py"
    echo
    echo "For more information, see README.md"
else
    echo
    echo "Installation completed with warnings."
    echo "The application may not work correctly."
    echo "Please check the error messages above."
fi
