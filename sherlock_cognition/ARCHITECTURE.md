# Maigret-Cognition Architecture

This document provides a detailed technical overview of the Maigret-Cognition system architecture, component design, and data flow.

## 🏗️ System Overview

Maigret-Cognition is designed as a modular, pipeline-based system that transforms username inputs into comprehensive identity correlation reports through multiple processing stages.

```mermaid
graph TD
    A[User Input] --> B[Streamlit Frontend]
    B --> C[Maigret Integration]
    C --> D[Profile Extraction]
    D --> E[Identity Correlation]
    E --> F[LLM Analysis]
    F --> G[Results Dashboard]
    
    H[Configuration] --> B
    I[API Keys] --> F
    J[Models & Weights] --> E
```

## 📁 Project Structure

```
maigret_cognition/
├── app.py                    # Main Streamlit application
├── requirements.txt          # Python dependencies
├── test_pipeline.py         # End-to-end testing
├── .env.example             # Environment configuration template
├── README.md                # User documentation
├── SETUP.md                 # Installation guide
├── ARCHITECTURE.md          # This file
│
├── src/                     # Core application modules
│   ├── maigret_integration/ # Maigret wrapper and search logic
│   │   ├── __init__.py
│   │   └── maigret_runner.py
│   │
│   ├── correlation_engine/  # Identity correlation algorithms
│   │   ├── __init__.py
│   │   ├── profile_extractor.py
│   │   └── identity_correlator.py
│   │
│   └── llm_integration/     # AI analysis integration
│       ├── __init__.py
│       └── llm_analyzer.py
│
├── data/                    # Data storage (created at runtime)
├── config/                  # Configuration files
└── tests/                   # Additional test files
```

## 🔧 Core Components

### 1. Maigret Integration (`maigret_integration/`)

**Purpose**: Wrapper for Maigret OSINT tool to discover username presence across platforms.

#### `MaigretRunner` Class

```python
class MaigretRunner:
    def __init__(self, timeout: int = 300):
        self.timeout = timeout
        
    def run_search(self, username: str, max_sites: int = 50) -> Dict[str, Any]:
        # Executes Maigret search
        # Parses JSON results
        # Returns standardized profile data
```

**Key Features**:
- **Auto-installation**: Checks and installs Maigret if needed
- **Error handling**: Graceful failure with meaningful messages  
- **Rate limiting**: Respects platform timeouts
- **Result parsing**: Converts Maigret output to standard format

**Data Flow**:
```
Username → Maigret CLI → JSON Results → Profile Objects
```

**Output Format**:
```python
{
    'profiles': [
        {
            'platform': 'GitHub',
            'username': 'target_user',
            'url': 'https://github.com/target_user',
            'exists': True,
            'bio': None,           # Filled by profile extractor
            'location': None,      # Filled by profile extractor  
            'profile_image_url': None,
            'additional_info': {...}
        }
    ],
    'total_found': 5,
    'metadata': {
        'username': 'target_user',
        'maigret_return_code': 0,
        'max_sites_checked': 50
    }
}
```

### 2. Correlation Engine (`correlation_engine/`)

**Purpose**: Advanced algorithms for profile analysis and identity correlation.

#### `ProfileExtractor` Class

**Responsibility**: Web scraping and profile data enhancement.

```python
class ProfileExtractor:
    def __init__(self, timeout: int = 10, delay: float = 1.0):
        self.session = requests.Session()
        self.platform_selectors = {...}  # CSS selectors by platform
        
    def extract_profile_details(self, profiles: List[Dict]) -> List[Dict]:
        # Scrapes profile pages
        # Extracts bio, location, images, metadata
        # Returns enhanced profile data
```

**Features**:
- **Platform-specific scrapers**: Custom logic for major platforms
- **Rate limiting**: Configurable delays between requests
- **Error resilience**: Continues analysis if some profiles fail
- **Metadata extraction**: Open Graph, Twitter Cards, page metadata

#### `IdentityCorrelator` Class

**Responsibility**: Core identity correlation logic and scoring.

```python
class IdentityCorrelator:
    def __init__(self, threshold: float = 0.6):
        self.weights = {
            'username_similarity': 0.3,
            'bio_similarity': 0.25, 
            'location_similarity': 0.2,
            'name_similarity': 0.15,
            'image_similarity': 0.1
        }
        
    def correlate_profiles(self, profiles: List[Dict]) -> Dict[str, Any]:
        # Calculates pairwise similarities
        # Applies weighted scoring
        # Generates reasoning and conflicts
        # Returns correlation analysis
```

**Similarity Algorithms**:

1. **Username Similarity**:
   - Fuzzy string matching (RapidFuzz)
   - Pattern recognition (numbers, special chars)
   - Base name extraction
   - Common transformation detection

2. **Bio Similarity**:
   - TF-IDF vectorization  
   - Cosine similarity calculation
   - Keyword overlap analysis
   - Semantic content matching

3. **Location Similarity**:
   - Geographic component parsing
   - Fuzzy location matching
   - Hierarchical matching (city → state → country)
   - Address normalization

4. **Name Similarity**:
   - Display name comparison
   - Partial name matching
   - Nickname detection
   - Cultural name variations

5. **Image Similarity**:
   - URL-based comparison (basic)
   - Future: Computer vision analysis

**Scoring Algorithm**:
```python
def weighted_score(similarities):
    total_weight = sum(weights.values())
    weighted_sum = sum(sim * weight for sim, weight in zip(similarities, weights.values()))
    return weighted_sum / total_weight
```

### 3. LLM Integration (`llm_integration/`)

**Purpose**: AI-powered analysis enhancement using large language models.

#### `LLMAnalyzer` Class

```python
class LLMAnalyzer:
    def __init__(self, provider: str = "openrouter"):
        self.provider = provider
        self.client = openai.OpenAI(...)  # Provider-specific client
        
    def analyze_correlation(self, profiles: List[Dict], correlation_data: Dict) -> Dict:
        # Prepares structured data for LLM
        # Sends analysis prompt
        # Parses and validates response
        # Merges with algorithmic analysis
```

**Supported Providers**:
- **OpenRouter**: Multiple models, free tiers available
- **Groq**: Fast inference, Llama models
- **Together.ai**: Open source model focus

**Prompt Engineering**:
- **System prompt**: Establishes expert analyst role
- **Structured input**: JSON format for consistency
- **Output format**: Validated JSON response
- **Error handling**: Fallback parsing for non-JSON responses

**Analysis Enhancement**:
- **Pattern recognition**: Beyond algorithmic detection
- **Contextual reasoning**: Understanding profile context
- **Confidence calibration**: AI-adjusted confidence scores
- **Conflict identification**: Detecting contradictory evidence

### 4. Streamlit Frontend (`app.py`)

**Purpose**: Interactive web interface for system operation and result visualization.

#### Architecture

```python
def main():
    # Header and configuration
    # Sidebar controls
    # Main analysis interface
    # Results dashboard
    
def run_analysis():
    # Progress tracking
    # Component orchestration  
    # Error handling
    # Result storage

def display_results():
    # Overview dashboard
    # Profile details
    # Correlation analysis
    # Statistical insights
```

**UI Components**:
- **Configuration Panel**: Search parameters, API settings
- **Analysis Interface**: Username input, progress tracking
- **Results Dashboard**: Multi-tab result display
- **Visualization**: Charts, graphs, confidence meters

**State Management**:
- **Session state**: Preserves results across interactions
- **Caching**: Optimizes performance for repeated analyses
- **Error handling**: User-friendly error messages

## 🔄 Data Flow

### 1. Input Processing

```
User Input → Validation → Configuration → Search Execution
```

**Validation Rules**:
- Username format checking
- Parameter range validation  
- API key verification (if using LLM)

### 2. Search and Discovery

```
Username → Maigret → Platform APIs → Raw Results → Parsed Profiles
```

**Error Handling**:
- Network timeouts
- Platform restrictions
- Rate limiting
- Invalid responses

### 3. Profile Enhancement

```
Basic Profiles → Web Scraping → Metadata Extraction → Enhanced Profiles
```

**Extraction Strategy**:
- Platform-specific CSS selectors
- Fallback to generic selectors
- Error tolerance for inaccessible profiles

### 4. Correlation Analysis

```
Enhanced Profiles → Pairwise Comparison → Weighted Scoring → Correlation Results
```

**Processing Pipeline**:
1. Calculate similarity matrices
2. Apply weighted scoring
3. Generate reasoning
4. Identify conflicts
5. Determine confidence

### 5. AI Enhancement (Optional)

```
Correlation Results → LLM Analysis → Enhanced Reasoning → Final Results
```

**AI Processing**:
1. Structure data for AI consumption
2. Send analysis prompt
3. Parse AI response
4. Validate and merge results
5. Update confidence scores

### 6. Result Presentation

```
Final Results → Visualization → Interactive Dashboard → User Interface
```

**Display Components**:
- Confidence gauge
- Platform distribution
- Similarity matrices
- Reasoning explanations
- Technical details

## 🛡️ Security Architecture

### Authentication & Authorization

- **No user authentication**: Single-user desktop application
- **API key management**: Secure storage in environment variables
- **Rate limiting**: Respects platform and API limits

### Data Protection

- **No persistent storage**: Results exist only in session
- **Public data only**: No private information collection
- **Temporary files**: Cleaned up automatically
- **Memory management**: Efficient data handling

### Network Security

- **HTTPS enforcement**: All API calls use encryption
- **Request validation**: Input sanitization
- **Error disclosure**: Limited error information exposure
- **Timeout handling**: Prevents hanging connections

## 📊 Performance Considerations

### Scalability

**Current Design** (Single User):
- **Memory**: ~200MB base + 100MB per 50 profiles
- **CPU**: I/O bound during scraping, CPU bound during correlation
- **Network**: Limited by platform rate limits
- **Storage**: Minimal persistent storage

**Optimization Strategies**:
- **Parallel processing**: Profile extraction concurrency
- **Caching**: Avoid redundant scraping
- **Batch processing**: Efficient data structure usage
- **Memory management**: Garbage collection optimization

### Bottlenecks

1. **Network I/O**: Profile scraping is slowest component
2. **AI API calls**: LLM analysis adds latency
3. **Text processing**: TF-IDF computation for large bios
4. **UI rendering**: Large result sets in Streamlit

**Mitigation**:
- Configurable timeouts
- Asynchronous processing where possible  
- Progress indicators for user feedback
- Result pagination for large datasets

## 🔌 Integration Points

### External Dependencies

**Core Dependencies**:
- **Maigret**: OSINT enumeration engine
- **Streamlit**: Web interface framework
- **Requests**: HTTP client for scraping
- **BeautifulSoup**: HTML parsing
- **RapidFuzz**: Fast string matching
- **Scikit-learn**: Machine learning utilities

**AI Dependencies**:
- **OpenAI**: LLM API client
- **Sentence-Transformers**: Text embeddings (future use)
- **NumPy**: Numerical computations
- **Pandas**: Data manipulation

### API Integrations

**LLM Providers**:
- OpenRouter API
- Groq API  
- Together.ai API

**Platform APIs** (via Maigret):
- Social media platforms (400+)
- Professional networks
- Code repositories
- Forums and communities

## 🧪 Testing Architecture

### Test Strategy

```
Unit Tests → Integration Tests → End-to-End Tests → User Acceptance
```

**Test Categories**:
1. **Component tests**: Individual class functionality
2. **Integration tests**: Component interaction
3. **Pipeline tests**: Full system workflow
4. **Performance tests**: Load and stress testing
5. **Security tests**: Input validation and error handling

### Test Implementation

```python
# test_pipeline.py structure
def test_maigret_integration():     # Maigret wrapper functionality
def test_profile_extraction():     # Web scraping and parsing  
def test_identity_correlation():   # Correlation algorithms
def test_llm_integration():        # AI analysis integration
def test_complete_pipeline():      # Full system test
```

**Continuous Integration**:
- Automated test execution
- Code quality checks
- Security vulnerability scanning
- Performance regression testing

## 🔮 Future Architecture

### Planned Enhancements

1. **Microservices Architecture**:
   - API-based service separation
   - Container deployment
   - Horizontal scalability

2. **Advanced Analytics**:
   - Machine learning model training
   - Behavioral pattern analysis
   - Temporal correlation tracking

3. **Enhanced Security**:
   - User authentication system
   - Role-based access control
   - Audit logging

4. **Performance Optimization**:
   - Asynchronous processing pipeline
   - Caching layer implementation
   - Database integration

### Technology Roadmap

- **Backend**: FastAPI → Microservices
- **Frontend**: Streamlit → React/Vue.js
- **Database**: File-based → PostgreSQL/MongoDB
- **Deployment**: Local → Docker → Kubernetes
- **Monitoring**: Logs → Metrics → APM

---

This architecture is designed for **educational purposes** and **prototype development**. Production deployment would require additional security hardening, scalability improvements, and operational tooling.