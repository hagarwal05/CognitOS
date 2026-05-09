#!/bin/bash

# Maigret-Cognition Startup Script
# This script handles virtual environment activation and application startup

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Python 3.8+ is available
check_python() {
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
        REQUIRED_VERSION="3.8"
        
        if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" = "$REQUIRED_VERSION" ]; then
            print_success "Python $PYTHON_VERSION detected"
            return 0
        else
            print_error "Python 3.8+ required, found $PYTHON_VERSION"
            return 1
        fi
    else
        print_error "Python 3 not found. Please install Python 3.8+"
        return 1
    fi
}

# Create virtual environment if it doesn't exist
setup_venv() {
    if [ ! -d "venv" ]; then
        print_status "Creating virtual environment..."
        python3 -m venv venv
        print_success "Virtual environment created"
    else
        print_status "Virtual environment already exists"
    fi
}

# Activate virtual environment
activate_venv() {
    print_status "Activating virtual environment..."
    source venv/bin/activate
    print_success "Virtual environment activated"
}

# Install dependencies
install_deps() {
    print_status "Checking dependencies..."
    
    if [ -f "requirements.txt" ]; then
        pip install --upgrade pip
        pip install -r requirements.txt
        print_success "Dependencies installed"
    else
        print_error "requirements.txt not found"
        return 1
    fi
}

# Run tests
run_tests() {
    if [ "$1" == "--test" ] || [ "$1" == "-t" ]; then
        print_status "Running system tests..."
        python test_pipeline.py
        
        if [ $? -eq 0 ]; then
            print_success "All tests passed!"
        else
            print_warning "Some tests failed. Check output above."
            read -p "Continue anyway? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                print_status "Exiting..."
                exit 1
            fi
        fi
    fi
}

# Start Streamlit application
start_app() {
    print_status "Starting Maigret-Cognition..."
    print_status "Application will open in your browser"
    print_status "Press Ctrl+C to stop the application"
    echo
    
    # Check if port is available
    if lsof -Pi :8501 -sTCP:LISTEN -t >/dev/null 2>&1; then
        print_warning "Port 8501 is already in use"
        print_status "Trying alternative port 8502..."
        streamlit run app.py --server.port 8502
    else
        streamlit run app.py
    fi
}

# Main execution
main() {
    echo "================================================"
    echo "🕵️  Maigret-Cognition OSINT System"
    echo "================================================"
    echo
    
    # Change to script directory
    cd "$(dirname "$0")"
    
    # Check system requirements
    print_status "Checking system requirements..."
    check_python || exit 1
    
    # Setup environment
    setup_venv || exit 1
    activate_venv || exit 1
    install_deps || exit 1
    
    # Run tests if requested
    run_tests "$1"
    
    # Start application
    start_app
}

# Handle command line arguments
case "$1" in
    --help|-h)
        echo "Maigret-Cognition Startup Script"
        echo
        echo "Usage: $0 [options]"
        echo
        echo "Options:"
        echo "  --test, -t    Run system tests before starting"
        echo "  --help, -h    Show this help message"
        echo
        echo "Environment Setup:"
        echo "  1. Creates Python virtual environment if needed"
        echo "  2. Installs required dependencies"
        echo "  3. Runs optional system tests"
        echo "  4. Starts Streamlit application"
        echo
        echo "Requirements:"
        echo "  - Python 3.8+"
        echo "  - Internet connection"
        echo "  - 4GB+ RAM recommended"
        exit 0
        ;;
    *)
        main "$1"
        ;;
esac