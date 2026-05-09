# Sherlock-Cognition

**OSINT Identity Correlation System**

A comprehensive Open Source Intelligence (OSINT) tool that combines the power of Sherlock username enumeration with advanced AI-powered identity correlation analysis. This system discovers social media profiles across 400+ platforms and uses machine learning algorithms to determine if profiles likely belong to the same person.

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-Educational%20Prototype-yellow.svg)

## 🎯 Features

### 🔍 **Username Discovery**
- **Multi-platform Search**: Searches 400+ social media platforms using Sherlock
- **Automated Profile Detection**: Finds existing accounts across the web  
- **Rate Limiting**: Respects platform limits with intelligent delays
- **Comprehensive Coverage**: Includes major platforms like GitHub, Twitter, Instagram, LinkedIn, etc.

### 📊 **Profile Analysis**
- **Metadata Extraction**: Gathers bio, location, profile images, and other data
- **Smart Web Scraping**: Extracts additional information from profile pages
- **Data Normalization**: Cleans and standardizes profile information
- **Error Handling**: Graceful handling of inaccessible or protected profiles

### 🧠 **Identity Correlation Engine**
- **Multi-factor Analysis**: Compares usernames, bios, locations, names, and images
- **Fuzzy Matching**: Uses advanced string similarity algorithms
- **Semantic Analysis**: TF-IDF and cosine similarity for bio comparison
- **Pattern Recognition**: Detects common username transformation patterns
- **Weighted Scoring**: Intelligent combination of different similarity factors

### 🤖 **AI-Powered Enhancement**
- **LLM Integration**: Supports OpenRouter, Groq, and Together.ai
- **Advanced Reasoning**: AI analyzes patterns beyond algorithmic detection
- **Explainable Results**: Clear reasoning for correlation decisions
- **Multiple Models**: Compatible with Llama, GPT, Claude, and other models
- **Cost-Efficient**: Uses free and low-cost model options

### 📱 **Interactive Frontend**
- **Streamlit Dashboard**: Clean, intuitive web interface
- **Real-time Progress**: Live updates during analysis
- **Visual Analytics**: Charts and graphs for correlation confidence
- **Detailed Reports**: Comprehensive analysis with evidence and conflicts
- **Export Options**: JSON and CSV output for further analysis

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Streamlit     │    │   Sherlock      │    │   Profile       │
│   Frontend      │───▶│   Integration   │───▶│   Extraction    │
│                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                                              │
         ▼                                              ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Results       │◀───│   LLM          │◀───│   Correlation   │
│   Dashboard     │    │   Analysis      │    │   Engine        │
│                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Git
- 4GB+ RAM recommended

### Installation

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd maigret_cognition
   ```

2. **Create Virtual Environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure API Keys** (Optional - for AI analysis)
   ```bash
   cp .env.example .env
   # Edit .env and add your API keys
   ```

5. **Test Installation**
   ```bash
   python test_pipeline.py
   ```

6. **Run the Application**
   ```bash
   streamlit run app.py
   ```

The application will open in your browser at `http://localhost:8501`

## 🔧 Configuration

### Environment Variables

Create a `.env` file based on `.env.example`:

```bash
# OpenRouter (Recommended - Free tier available)
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=meta-llama/llama-3-8b-instruct:free

# Alternative: Groq (Fast inference)
# GROQ_API_KEY=your_key_here
# GROQ_MODEL=llama3-8b-8192

# Alternative: Together.ai
# TOGETHER_API_KEY=your_key_here
# TOGETHER_MODEL=meta-llama/Llama-2-7b-chat-hf

# Application Settings
MAX_PROFILES=50
CORRELATION_THRESHOLD=0.6
DEBUG_MODE=false
```

### API Key Setup

#### OpenRouter (Recommended)
1. Visit [OpenRouter](https://openrouter.ai)
2. Sign up for free account
3. Get API key from dashboard
4. Many models have free tiers

#### Groq (Fast & Free)
1. Visit [Groq](https://groq.com)
2. Sign up for developer account
3. Get API key
4. Free tier with rate limits

#### Together.ai
1. Visit [Together.ai](https://together.ai)
2. Sign up for account
3. Get API key
4. Pay-per-use pricing

## 📖 Usage

### Basic Analysis

1. **Start the Application**
   ```bash
   streamlit run app.py
   ```

2. **Enter Target Username**
   - Input the username you want to analyze
   - Click "Start Analysis"

3. **Configure Settings** (Optional)
   - Adjust max sites to check (10-100)
   - Set search timeout (60-600 seconds)
   - Enable/disable profile extraction
   - Choose AI analysis provider

4. **Review Results**
   - Overview tab: Confidence score and summary
   - Profiles tab: Discovered accounts
   - Analysis tab: Detailed reasoning
   - Insights tab: Statistics and patterns

### Advanced Usage

#### Command Line Interface

```python
from src.sherlock_integration import SherlockRunner
from src.correlation_engine import ProfileExtractor, IdentityCorrelator
from src.llm_integration import LLMAnalyzer

# Search for profiles
runner = SherlockRunner()
search_results = runner.run_search(\"target_username\", max_sites=50)

# Extract profile details
extractor = ProfileExtractor()
enhanced_profiles = extractor.extract_profile_details(search_results['profiles'])

# Analyze correlation
correlator = IdentityCorrelator()
correlation = correlator.correlate_profiles(enhanced_profiles)

# Optional: AI analysis
analyzer = LLMAnalyzer(provider=\"openrouter\")
final_results = analyzer.analyze_correlation(enhanced_profiles, correlation)

print(f\"Confidence: {final_results['combined_confidence_score']:.2%}\")
```

#### Batch Processing

```python
usernames = [\"user1\", \"user2\", \"user3\"]
results = []

for username in usernames:
    result = runner.run_search(username)
    correlation = correlator.correlate_profiles(result['profiles'])
    results.append({
        'username': username,
        'confidence': correlation['confidence_score'],
        'profiles_found': len(result['profiles'])
    })
```

## 🔬 Technical Details

### Correlation Algorithm

The identity correlation engine uses a weighted scoring system:

```python
weights = {
    'username_similarity': 0.3,    # Username pattern matching
    'bio_similarity': 0.25,        # Semantic bio analysis  
    'location_similarity': 0.2,    # Geographic matching
    'name_similarity': 0.15,       # Display name comparison
    'image_similarity': 0.1        # Profile image analysis
}
```

#### Username Similarity
- Fuzzy string matching (Levenshtein distance)
- Pattern recognition (numbers, special chars)
- Common transformation detection
- Base name extraction

#### Bio Similarity
- TF-IDF vectorization
- Cosine similarity calculation
- Keyword extraction and matching
- Semantic analysis

#### Location Similarity
- Geographic component extraction
- Partial matching (city, state, country)
- Fuzzy location matching
- Address normalization

### AI Analysis

The LLM integration enhances correlation with:
- **Advanced pattern detection**
- **Contextual understanding**
- **Explainable reasoning**
- **Confidence calibration**
- **Conflict identification**

Models are prompted to:
1. Analyze structured profile data
2. Identify key similarities and conflicts
3. Provide step-by-step reasoning
4. Assign calibrated confidence scores
5. Generate actionable recommendations

### Performance

- **Search Time**: 30 seconds - 5 minutes (depending on sites)
- **Memory Usage**: ~200MB base + ~100MB per 50 profiles
- **API Costs**: ~$0.001-0.01 per analysis with AI (many free options)
- **Scalability**: Designed for single-user analysis

## 📊 Sample Results

### High Confidence Match (85%)

```
Identity Correlation Report
----------------------------------------
Confidence: 85%

Key Similarities:
• Similar usernames: john_smith ↔ johnsmith123
• Both profiles mention "software engineering"
• Same location: San Francisco, CA
• Consistent display name: John Smith
• Profile creation timeline matches

Potential Conflicts:
• Different profile pictures
• One account missing bio information

Recommendation: Very likely the same person
```

### Low Confidence Match (23%)

```
Identity Correlation Report
----------------------------------------
Confidence: 23%

Key Similarities:
• Found across 2 platforms
• Similar username base pattern

Potential Conflicts:
• Completely different bio content
• Different geographical locations (NYC vs LA)
• Inconsistent profile information
• No semantic overlap in interests

Recommendation: Unlikely to be the same person
```

## 🛡️ Ethics and Legal Considerations

### Educational Purpose Only

This tool is designed for:
- ✅ Security research and education
- ✅ Legitimate OSINT training
- ✅ Academic research projects
- ✅ Personal security audits
- ✅ Digital footprint analysis

### Responsible Use Guidelines

- **Respect Privacy**: Only analyze public information
- **Follow Terms of Service**: Respect platform policies
- **Legal Compliance**: Follow applicable laws and regulations
- **No Harassment**: Do not use for stalking or harassment
- **Data Protection**: Handle results responsibly

### Limitations

- **Public Data Only**: Only analyzes publicly available information
- **No Guarantees**: Results are probabilistic, not definitive
- **Platform Dependence**: Limited by platform accessibility
- **Rate Limiting**: Respects platform rate limits
- **False Positives/Negatives**: Algorithm limitations exist

## 🧪 Testing

### Run Test Suite

```bash
python test_pipeline.py
```

Tests include:
- ✅ Maigret integration
- ✅ Profile extraction
- ✅ Identity correlation
- ⚠️ LLM integration (requires API keys)
- ✅ Complete pipeline

### Manual Testing

```bash
# Test individual components
python -c \"
from src.sherlock_integration import SherlockRunner
runner = SherlockRunner()
print('Maigret installed:', runner.is_maigret_installed())
\"
```

### Debug Mode

Enable debug logging:

```bash
export DEBUG_MODE=true
python app.py
```

## 🤝 Contributing

### Development Setup

1. **Fork the repository**
2. **Create feature branch**: `git checkout -b feature-name`
3. **Install dev dependencies**: `pip install -r requirements.txt`
4. **Run tests**: `python test_pipeline.py`
5. **Submit pull request**

### Code Style

- Follow PEP 8 guidelines
- Use type hints where possible
- Add docstrings for all functions
- Include error handling
- Write comprehensive tests

### Areas for Contribution

- 🔍 Additional platform support
- 🧠 Enhanced correlation algorithms
- 🤖 New LLM provider integrations
- 📊 Advanced visualization features
- 🚀 Performance optimizations
- 📱 Mobile-friendly interface
- 🌐 Multi-language support

## 📋 Changelog

### v1.0.0 (Current)
- ✅ Initial release
- ✅ Maigret integration
- ✅ Multi-factor correlation engine
- ✅ LLM analysis integration
- ✅ Streamlit frontend
- ✅ Comprehensive testing

### Roadmap
- 🔄 Enhanced image analysis
- 🔄 Advanced visualization
- 🔄 Batch processing interface
- 🔄 API endpoint creation
- 🔄 Docker containerization
- 🔄 Cloud deployment options

## ❓ Troubleshooting

### Common Issues

**1. Maigret Installation Failed**
```bash
# Solution: Install manually
pip install maigret
```

**2. Profile Extraction Errors**
```bash
# Check network connectivity
# Verify target URLs are accessible
# Review rate limiting settings
```

**3. LLM API Errors**
```bash
# Verify API key is correct
# Check account credits/limits
# Try alternative provider
```

**4. Memory Issues**
```bash
# Reduce max_sites parameter
# Close other applications
# Use smaller batch sizes
```

### Getting Help

- 📖 Check this documentation
- 🧪 Run test suite for diagnostics
- 🐛 Enable debug mode for detailed logs
- 💬 Open GitHub issue with logs

## 📄 License

MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

- **Maigret**: Core OSINT enumeration engine
- **Streamlit**: Web interface framework
- **Sentence Transformers**: Semantic analysis
- **RapidFuzz**: Fast string matching
- **OpenRouter/Groq/Together.ai**: LLM API providers

## 📞 Support

For questions or issues:
- 📧 Open GitHub issue
- 📖 Check documentation
- 🧪 Run test suite

---

⚠️ **Educational Use Only**: This tool is for learning and legitimate security research. Use responsibly and ethically.

🔒 **Privacy First**: Only processes publicly available information. No private data collection or storage.

🎓 **Class Project**: This is a prototype for educational purposes, not a production-ready system.