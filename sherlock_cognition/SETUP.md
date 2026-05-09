# Setup Guide for Maigret-Cognition

This guide provides step-by-step instructions for setting up the Maigret-Cognition OSINT system on different platforms.

## 📋 System Requirements

### Minimum Requirements
- **OS**: Linux, macOS, or Windows 10+
- **Python**: 3.8 or higher
- **Memory**: 4GB RAM
- **Storage**: 2GB free space
- **Network**: Internet connection required

### Recommended Requirements
- **Memory**: 8GB+ RAM
- **CPU**: Multi-core processor
- **Storage**: 5GB+ free space
- **Python**: 3.9+ for best compatibility

## 🖥️ Platform-Specific Setup

### macOS Setup

1. **Install Python**
   ```bash
   # Using Homebrew (recommended)
   brew install python@3.9
   
   # Or download from python.org
   # Verify installation
   python3 --version
   ```

2. **Install Git** (if not already installed)
   ```bash
   brew install git
   ```

3. **Clone and Setup**
   ```bash
   git clone <repository-url>
   cd maigret_cognition
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

### Linux (Ubuntu/Debian) Setup

1. **Update System**
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```

2. **Install Python and Dependencies**
   ```bash
   sudo apt install python3.9 python3.9-venv python3-pip git
   ```

3. **Clone and Setup**
   ```bash
   git clone <repository-url>
   cd maigret_cognition
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

### Windows Setup

1. **Install Python**
   - Download Python 3.9+ from [python.org](https://python.org)
   - ✅ Check "Add Python to PATH" during installation
   - ✅ Check "Install pip"

2. **Install Git**
   - Download from [git-scm.com](https://git-scm.com)

3. **Open Command Prompt or PowerShell**
   ```cmd
   git clone <repository-url>
   cd maigret_cognition
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

## 🔧 Configuration

### 1. Environment Setup

Copy the example environment file:
```bash
cp .env.example .env
```

Edit `.env` with your settings:
```bash
# Basic Configuration
MAX_PROFILES=50
CORRELATION_THRESHOLD=0.6
DEBUG_MODE=false

# AI Analysis (Optional but Recommended)
OPENROUTER_API_KEY=your_openrouter_key_here
OPENROUTER_MODEL=meta-llama/llama-3-8b-instruct:free
```

### 2. API Key Configuration

#### Option 1: OpenRouter (Recommended)

1. **Sign up** at [OpenRouter](https://openrouter.ai)
2. **Get API key** from dashboard
3. **Add to .env**:
   ```bash
   OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxx
   OPENROUTER_MODEL=meta-llama/llama-3-8b-instruct:free
   ```

**Benefits**:
- ✅ Free tier available
- ✅ Multiple model options
- ✅ Good documentation
- ✅ Reliable service

#### Option 2: Groq (Fast & Free)

1. **Sign up** at [Groq](https://console.groq.com)
2. **Generate API key**
3. **Add to .env**:
   ```bash
   GROQ_API_KEY=gsk_xxxxxxxxxxxxx
   GROQ_MODEL=llama3-8b-8192
   ```

**Benefits**:
- ✅ Very fast inference
- ✅ Free tier with rate limits
- ✅ High-quality models

#### Option 3: Together.ai

1. **Sign up** at [Together.ai](https://together.ai)
2. **Get API key**
3. **Add to .env**:
   ```bash
   TOGETHER_API_KEY=xxxxxxxxxxxxx
   TOGETHER_MODEL=meta-llama/Llama-2-7b-chat-hf
   ```

**Benefits**:
- ✅ Pay-per-use
- ✅ Many open-source models
- ✅ Good performance

## 🧪 Testing Installation

### Quick Test
```bash
python test_pipeline.py
```

### Expected Output
```
============================================================
Starting Maigret-Cognition Pipeline Tests
============================================================

==================== Maigret Integration ====================
✅ Maigret Integration PASSED

==================== Profile Extraction ====================
✅ Profile Extraction PASSED

==================== Identity Correlation ====================
✅ Identity Correlation PASSED

==================== LLM Integration ====================
⚠️ LLM Integration FAILED (API keys not configured) [OPTIONAL]

==================== Complete Pipeline ====================
✅ Complete Pipeline PASSED

============================================================
Tests passed: 4/5 (LLM test fails without API keys - this is normal)
```

### Individual Component Tests

Test Maigret installation:
```bash
python -c "
from src.maigret_integration import MaigretRunner
runner = MaigretRunner()
print('Maigret installed:', runner.is_maigret_installed())
"
```

Test correlation engine:
```bash
python -c "
import sys; sys.path.append('src')
from correlation_engine import IdentityCorrelator
correlator = IdentityCorrelator()
print('✅ Correlation engine working')
"
```

Test LLM integration (requires API key):
```bash
python -c "
import sys; sys.path.append('src')
from llm_integration import LLMAnalyzer
try:
    analyzer = LLMAnalyzer(provider='openrouter')
    result = analyzer.test_connection()
    print('LLM connection:', result)
except Exception as e:
    print('LLM test failed:', e)
"
```

## 🚀 Running the Application

### Start Streamlit App
```bash
# Activate virtual environment
source venv/bin/activate  # Linux/macOS
# OR
venv\Scripts\activate     # Windows

# Run application
streamlit run app.py
```

### Expected Startup
```
You can now view your Streamlit app in your browser.

Local URL: http://localhost:8501
Network URL: http://192.168.1.100:8501
```

## 🛠️ Advanced Configuration

### Performance Tuning

Edit configuration in `app.py` or via environment:

```bash
# Maximum sites to check (higher = slower but more comprehensive)
MAX_SITES=100

# Request timeout in seconds
TIMEOUT=300

# Enable profile detail extraction
EXTRACT_PROFILES=true

# Correlation confidence threshold
CORRELATION_THRESHOLD=0.6
```

### Memory Optimization

For systems with limited memory:

```bash
# Reduce max sites
MAX_SITES=25

# Disable profile extraction for faster analysis
EXTRACT_PROFILES=false

# Use smaller batch sizes
PROFILE_BATCH_SIZE=10
```

### Security Configuration

For production or sensitive environments:

```bash
# Enable debug mode only for troubleshooting
DEBUG_MODE=false

# Use secure API key storage
# Consider using environment variables instead of .env file

# Restrict network access if needed
# Configure firewall rules
```

## 🔒 Security Best Practices

### API Key Security

1. **Never commit API keys** to version control
2. **Use environment variables** for production
3. **Rotate keys regularly**
4. **Monitor usage** to detect unauthorized access

### Data Privacy

1. **Only analyze public information**
2. **Don't store sensitive results**
3. **Clear cache regularly**
4. **Follow data retention policies**

### Network Security

1. **Use HTTPS** for all API calls
2. **Configure firewall** if needed
3. **Monitor network traffic**
4. **Use VPN** for sensitive research

## 🐛 Troubleshooting

### Common Installation Issues

**1. Python Version Errors**
```bash
# Check Python version
python3 --version

# Install specific version if needed
pyenv install 3.9.7
pyenv global 3.9.7
```

**2. Permission Errors (macOS/Linux)**
```bash
# Don't use sudo with pip in virtual environment
# If needed, fix permissions:
sudo chown -R $(whoami) ~/.local
```

**3. Virtual Environment Issues**
```bash
# Remove and recreate virtual environment
rm -rf venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**4. Package Installation Failures**
```bash
# Update pip first
pip install --upgrade pip

# Install packages one by one to identify issues
pip install streamlit
pip install maigret
# etc.
```

### Runtime Issues

**1. Maigret Not Found**
```bash
# Install manually
pip install maigret

# Check PATH
which maigret
```

**2. Port Already in Use**
```bash
# Use different port
streamlit run app.py --server.port 8502
```

**3. Memory Issues**
```bash
# Monitor memory usage
htop  # Linux/macOS
# Reduce MAX_SITES if needed
```

**4. Network Timeouts**
```bash
# Increase timeout settings
export TIMEOUT=600
# Check internet connection
ping google.com
```

### LLM API Issues

**1. Authentication Errors**
```bash
# Verify API key format
echo $OPENROUTER_API_KEY
# Check account status on provider website
```

**2. Rate Limiting**
```bash
# Wait and retry
# Switch to different provider
# Use free tier limits
```

**3. Model Not Available**
```bash
# Check model name spelling
# Try different model
# Check provider documentation
```

## 📞 Getting Help

### Self-Help Resources

1. **Run diagnostics**: `python test_pipeline.py`
2. **Enable debug mode**: `DEBUG_MODE=true`
3. **Check logs** in terminal output
4. **Review error messages** carefully

### Common Solutions

- **Update dependencies**: `pip install -r requirements.txt --upgrade`
- **Clear cache**: Remove temporary files
- **Restart application**: Stop and restart Streamlit
- **Check network**: Verify internet connectivity

### Reporting Issues

When seeking help, include:
1. **Operating system** and version
2. **Python version**: `python3 --version`
3. **Error messages** (full text)
4. **Test results**: Output of `python test_pipeline.py`
5. **Configuration**: Relevant .env settings (without API keys)

---

🎓 This setup guide should get you up and running with Maigret-Cognition. The system is designed to be educational and user-friendly, but comprehensive OSINT analysis requires patience and understanding of the tools involved.