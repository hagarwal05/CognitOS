import streamlit as st
import json
import sys
import os
import time
import logging
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv

# Add src directory to Python path
src_path = Path(__file__).parent / 'src'
sys.path.append(str(src_path))

from sherlock_integration import SherlockRunner
from correlation_engine import ProfileExtractor, IdentityCorrelator
from llm_integration import LLMAnalyzer

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)

# Page configuration
st.set_page_config(
    page_title="Maigret-Cognition",
    page_icon="🕵️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .confidence-high {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 5px;
        padding: 0.75rem;
        margin: 0.5rem 0;
    }
    .confidence-medium {
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        border-radius: 5px;
        padding: 0.75rem;
        margin: 0.5rem 0;
    }
    .confidence-low {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 5px;
        padding: 0.75rem;
        margin: 0.5rem 0;
    }
    .profile-card {
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
        background-color: #f8f9fa;
    }
    .metric-card {
        background-color: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

def main():
    """Main Streamlit application."""
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🕵️ Sherlock-Cognition</h1>
        <h3>OSINT Identity Correlation System</h3>
        <p>Advanced username analysis with AI-powered identity correlation using Sherlock</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # LLM Provider Selection
        st.subheader("🤖 AI Analysis")
        llm_provider = st.selectbox(
            "LLM Provider",
            options=["openrouter", "groq", "together", "none"],
            index=0,
            help="Choose AI provider for enhanced analysis"
        )
        
        use_llm = llm_provider != "none"
        
        if use_llm:
            st.info(f"Using {llm_provider} for AI analysis")
            if not check_api_key(llm_provider):
                st.error(f"⚠️ {llm_provider.upper()}_API_KEY not found in environment")
                use_llm = False
        else:
            st.info("Using correlation engine only")
        
        # Search Configuration
        st.subheader("🔍 Search Settings")
        max_sites = st.number_input(
            "Max Sites to Check",
            min_value=10,
            max_value=100,
            value=50,
            step=10,
            help="Maximum number of sites to search"
        )
        
        timeout = st.number_input(
            "Search Timeout (seconds)",
            min_value=60,
            max_value=600,
            value=300,
            step=30,
            help="Maximum time to wait for search completion"
        )
        
        # Advanced Options
        with st.expander("🛠️ Advanced Options"):
            extract_profiles = st.checkbox(
                "Extract Profile Details",
                value=True,
                help="Scrape additional profile information from URLs"
            )
            
            correlation_threshold = st.slider(
                "Correlation Threshold",
                min_value=0.0,
                max_value=1.0,
                value=0.6,
                step=0.1,
                help="Minimum confidence score for positive correlation"
            )
    
    # Main content area
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("🎯 Username Analysis")
        
        # Username input
        username = st.text_input(
            "Target Username",
            placeholder="Enter username to analyze...",
            help="Username to search across social media platforms"
        )
        
        # Analysis button
        analyze_button = st.button(
            "🚀 Start Analysis",
            type="primary",
            disabled=not username.strip(),
            use_container_width=True
        )
        
        if username and analyze_button:
            st.session_state.analysis_requested = True
            st.session_state.target_username = username.strip()
    
    with col2:
        st.subheader("📊 Analysis Dashboard")
        
        if 'analysis_requested' in st.session_state and st.session_state.analysis_requested:
            run_analysis(
                st.session_state.target_username,
                max_sites,
                timeout,
                extract_profiles,
                use_llm,
                llm_provider,
                correlation_threshold
            )
            st.session_state.analysis_requested = False
        
        # Show example if no analysis has been run
        elif 'analysis_results' not in st.session_state:
            show_example_dashboard()

def check_api_key(provider: str) -> bool:
    """Check if API key is available for the specified provider."""
    key_mapping = {
        'openrouter': 'OPENROUTER_API_KEY',
        'groq': 'GROQ_API_KEY',
        'together': 'TOGETHER_API_KEY'
    }
    
    key_name = key_mapping.get(provider)
    return bool(os.getenv(key_name))

def run_analysis(username: str, max_sites: int, timeout: int, 
                extract_profiles: bool, use_llm: bool, llm_provider: str,
                correlation_threshold: float):
    """Run the complete analysis pipeline."""
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Step 1: Sherlock Search
        status_text.text("🔍 Running Sherlock OSINT search...")
        progress_bar.progress(10)
        
        runner = SherlockRunner(timeout=timeout)
        search_results = runner.run_search(username, max_sites=max_sites)
        
        profiles = search_results.get('profiles', [])
        
        if not profiles:
            st.error("❌ No profiles found for this username")
            return
        
        progress_bar.progress(30)
        
        # Step 2: Profile Enhancement
        if extract_profiles and profiles:
            status_text.text("📝 Extracting profile details...")
            
            extractor = ProfileExtractor(timeout=10, delay=0.5)
            enhanced_profiles = extractor.extract_profile_details(profiles)
            cleaned_profiles = extractor.clean_and_normalize_profiles(enhanced_profiles)
            
            progress_bar.progress(50)
        else:
            cleaned_profiles = profiles
        
        # Step 3: Correlation Analysis
        status_text.text("🧠 Analyzing identity correlation...")
        
        correlator = IdentityCorrelator(threshold=correlation_threshold)
        correlation_results = correlator.correlate_profiles(cleaned_profiles)
        
        progress_bar.progress(70)
        
        # Step 4: LLM Analysis (if enabled)
        if use_llm and len(cleaned_profiles) >= 2:
            status_text.text("🤖 Running AI analysis...")
            
            try:
                llm_analyzer = LLMAnalyzer(provider=llm_provider)
                final_results = llm_analyzer.analyze_correlation(cleaned_profiles, correlation_results)
                progress_bar.progress(90)
            except Exception as e:
                st.warning(f"⚠️ AI analysis failed: {e}")
                final_results = correlation_results
        else:
            final_results = correlation_results
        
        # Complete
        status_text.text("✅ Analysis complete!")
        progress_bar.progress(100)
        
        # Store results in session state
        st.session_state.analysis_results = {
            'username': username,
            'profiles': cleaned_profiles,
            'correlation': final_results,
            'search_metadata': search_results.get('metadata', {}),
            'used_llm': use_llm,
            'llm_provider': llm_provider if use_llm else None
        }
        
        time.sleep(1)  # Brief pause to show completion
        
        # Clear progress indicators
        progress_bar.empty()
        status_text.empty()
        
        # Display results
        display_analysis_results()
        
    except Exception as e:
        st.error(f"❌ Analysis failed: {str(e)}")
        st.exception(e)

def display_analysis_results():
    """Display the analysis results in an organized dashboard."""
    
    if 'analysis_results' not in st.session_state:
        return
    
    results = st.session_state.analysis_results
    profiles = results['profiles']
    correlation = results['correlation']
    
    # Main metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Profiles Found",
            len(profiles),
            help="Total number of profiles discovered"
        )
    
    with col2:
        confidence = correlation.get('combined_confidence_score', correlation.get('confidence_score', 0))
        st.metric(
            "Confidence Score",
            f"{confidence:.1%}",
            help="Overall confidence that profiles belong to same person"
        )
    
    with col3:
        strength = correlation.get('correlation_strength', 'unknown')
        st.metric(
            "Correlation",
            strength.replace('_', ' ').title(),
            help="Strength of identity correlation"
        )
    
    with col4:
        llm_used = results.get('used_llm', False)
        st.metric(
            "AI Analysis",
            "✓ Enabled" if llm_used else "✗ Disabled",
            help="Whether AI analysis was performed"
        )
    
    st.divider()
    
    # Tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["📋 Overview", "👥 Profiles", "🔍 Analysis", "📊 Insights"])
    
    with tab1:
        display_overview_tab(correlation, profiles)
    
    with tab2:
        display_profiles_tab(profiles)
    
    with tab3:
        display_analysis_tab(correlation)
    
    with tab4:
        display_insights_tab(correlation, profiles)

def display_overview_tab(correlation: dict, profiles: list):
    """Display overview summary tab."""
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Confidence visualization
        confidence = correlation.get('combined_confidence_score', correlation.get('confidence_score', 0))
        
        fig = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = confidence * 100,
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "Identity Confidence"},
            delta = {'reference': 60},
            gauge = {
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [0, 50], 'color': "lightgray"},
                    {'range': [50, 80], 'color': "yellow"},
                    {'range': [80, 100], 'color': "green"}],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 90}
            }
        ))
        
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Platform distribution
        platforms = [p.get('platform', 'Unknown') for p in profiles]
        platform_counts = pd.Series(platforms).value_counts()
        
        fig = px.pie(
            values=platform_counts.values,
            names=platform_counts.index,
            title="Platforms Coverage"
        )
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    
    # Summary text
    summary = correlation.get('summary', 'No summary available')
    
    if confidence >= 0.8:
        st.markdown(f"""
        <div class="confidence-high">
            <strong>🎯 High Confidence Result</strong><br>
            {summary}
        </div>
        """, unsafe_allow_html=True)
    elif confidence >= 0.6:
        st.markdown(f"""
        <div class="confidence-medium">
            <strong>⚠️ Moderate Confidence Result</strong><br>
            {summary}
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="confidence-low">
            <strong>❓ Low Confidence Result</strong><br>
            {summary}
        </div>
        """, unsafe_allow_html=True)

def display_profiles_tab(profiles: list):
    """Display discovered profiles tab."""
    
    st.subheader(f"📱 Discovered Profiles ({len(profiles)})")
    
    for i, profile in enumerate(profiles):
        with st.expander(f"{profile.get('platform', 'Unknown')} - {profile.get('username', 'N/A')}", expanded=i < 3):
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown(f"**Platform:** {profile.get('platform', 'Unknown')}")
                st.markdown(f"**Username:** {profile.get('username', 'N/A')}")
                st.markdown(f"**URL:** [{profile.get('url', 'N/A')}]({profile.get('url', '#')})")
                
                if profile.get('display_name'):
                    st.markdown(f"**Display Name:** {profile['display_name']}")
                
                if profile.get('bio'):
                    st.markdown(f"**Bio:** {profile['bio']}")
                
                if profile.get('location'):
                    st.markdown(f"**Location:** {profile['location']}")
            
            with col2:
                if profile.get('profile_image_url'):
                    try:
                        st.image(profile['profile_image_url'], width=100)
                    except:
                        st.text("🖼️ Image unavailable")
                
                # Status indicators
                if profile.get('extraction_error'):
                    st.error("⚠️ Extraction Error")
                else:
                    st.success("✅ Data Extracted")
                
                # Metadata info
                metadata = profile.get('metadata', {})
                if metadata:
                    st.info(f"📊 {len(metadata)} metadata fields")

def display_analysis_tab(correlation: dict):
    """Display detailed analysis tab."""
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🔍 Key Evidence")
        
        # Reasoning
        reasoning = correlation.get('reasoning', [])
        if reasoning:
            for reason in reasoning:
                st.markdown(f"• {reason}")
        
        # LLM similarities if available
        llm_similarities = correlation.get('llm_similarities', [])
        if llm_similarities:
            st.markdown("**AI-Identified Similarities:**")
            for similarity in llm_similarities:
                st.markdown(f"• {similarity}")
    
    with col2:
        st.subheader("⚠️ Potential Conflicts")
        
        # Conflicts
        conflicts = correlation.get('potential_conflicts', [])
        if conflicts:
            for conflict in conflicts:
                st.markdown(f"• {conflict}")
        
        # LLM conflicts if available
        llm_conflicts = correlation.get('llm_conflicts', [])
        if llm_conflicts:
            st.markdown("**AI-Identified Conflicts:**")
            for conflict in llm_conflicts:
                st.markdown(f"• {conflict}")
    
    # LLM Analysis section
    if 'llm_analysis' in correlation:
        st.subheader("🤖 AI Analysis")
        
        llm_analysis = correlation['llm_analysis']
        
        if llm_analysis.get('analysis_summary'):
            st.markdown(f"**Summary:** {llm_analysis['analysis_summary']}")
        
        if llm_analysis.get('detailed_reasoning'):
            with st.expander("Detailed AI Reasoning"):
                st.markdown(llm_analysis['detailed_reasoning'])
        
        if llm_analysis.get('recommendation'):
            st.info(f"**Recommendation:** {llm_analysis['recommendation']}")
    
    # Profile pair analysis
    if correlation.get('profile_pairs'):
        st.subheader("👥 Pairwise Analysis")
        
        pairs_df = []
        for pair in correlation['profile_pairs']:
            pairs_df.append({
                'Profile 1': f"{pair['profile1']['platform']} - {pair['profile1']['username']}",
                'Profile 2': f"{pair['profile2']['platform']} - {pair['profile2']['username']}",
                'Similarity': f"{pair['overall_similarity']:.2%}",
                'Username': f"{pair['scores']['username_similarity']:.2%}",
                'Bio': f"{pair['scores']['bio_similarity']:.2%}",
                'Location': f"{pair['scores']['location_similarity']:.2%}"
            })
        
        if pairs_df:
            df = pd.DataFrame(pairs_df)
            st.dataframe(df, use_container_width=True)

def display_insights_tab(correlation: dict, profiles: list):
    """Display insights and statistics tab."""
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📈 Profile Statistics")
        
        # Data completeness
        with_bio = len([p for p in profiles if p.get('bio')])
        with_location = len([p for p in profiles if p.get('location')])
        with_image = len([p for p in profiles if p.get('profile_image_url')])
        with_name = len([p for p in profiles if p.get('display_name')])
        
        completeness_data = {
            'Field': ['Bio', 'Location', 'Image', 'Display Name'],
            'Available': [with_bio, with_location, with_image, with_name],
            'Total': [len(profiles)] * 4
        }
        
        df = pd.DataFrame(completeness_data)
        df['Percentage'] = (df['Available'] / df['Total']) * 100
        
        fig = px.bar(
            df,
            x='Field',
            y='Percentage',
            title='Data Completeness',
            color='Percentage',
            color_continuous_scale='Viridis'
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🎯 Similarity Distribution")
        
        # Similarity scores distribution
        if correlation.get('profile_pairs'):
            similarities = [pair['overall_similarity'] for pair in correlation['profile_pairs']]
            
            fig = px.histogram(
                x=similarities,
                title='Profile Pair Similarity Scores',
                nbins=20,
                labels={'x': 'Similarity Score', 'y': 'Count'}
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
    
    # Additional insights
    if correlation.get('additional_insights'):
        st.subheader("💡 Additional Insights")
        
        insights = correlation['additional_insights']
        for insight in insights:
            st.markdown(f"• {insight}")
    
    # Detailed analysis data
    if correlation.get('detailed_analysis'):
        with st.expander("📊 Technical Details"):
            st.json(correlation['detailed_analysis'])

def show_example_dashboard():
    """Show example dashboard when no analysis has been run."""
    
    st.info("👆 Enter a username and click 'Start Analysis' to begin OSINT correlation analysis")
    
    st.markdown("### 🎯 What This Tool Does")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **🔍 Discovery**
        - Searches 400+ platforms using Sherlock
        - Finds matching usernames
        - Extracts profile data
        """)
    
    with col2:
        st.markdown("""
        **🧠 Analysis**
        - Compares profile similarities
        - Analyzes correlation patterns
        - Calculates confidence scores
        """)
    
    with col3:
        st.markdown("""
        **🤖 AI Enhancement**
        - LLM-powered reasoning
        - Advanced pattern detection
        - Explainable results
        """)
    
    st.markdown("### 🛡️ Ethics Notice")
    st.warning("""
    This tool is designed for educational purposes and legitimate OSINT research only.
    - Respect privacy and terms of service
    - Use only for authorized investigations
    - Follow applicable laws and regulations
    """)

if __name__ == "__main__":
    main()