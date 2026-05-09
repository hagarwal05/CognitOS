import streamlit as st
import time
import sys
from pathlib import Path
import logging
from typing import Dict, List, Any, Optional

# Add src directory to path
src_path = Path(__file__).parent / 'src'
sys.path.append(str(src_path))

from maigret_runner import run_search
from enhanced_correlator import EnhancedIdentityCorrelator
from llm_analyzer import analyze_with_llm

# Configure page
st.set_page_config(
    page_title="CognitOS Identity Analyzer",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Modern Professional OSINT UI
st.markdown("""
<style>
    /* Professional dark theme */
    .stApp {
        background: linear-gradient(135deg, #0c0c1f 0%, #1a1a2e 100%);
        color: #ffffff;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: linear-gradient(180deg, #16213e 0%, #1a1a2e 100%);
        border-right: 2px solid #4f46e5;
    }
    
    /* Main content area */
    .main {
        padding: 1rem 2rem;
    }
    
    /* Professional header */
    .osint-header {
        text-align: center;
        margin-bottom: 2rem;
        padding: 2rem 0;
        background: linear-gradient(135deg, rgba(79, 70, 229, 0.1) 0%, rgba(99, 102, 241, 0.1) 100%);
        border-radius: 16px;
        border: 1px solid rgba(79, 70, 229, 0.3);
    }
    
    .osint-title {
        font-size: 2.8rem;
        font-weight: 700;
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.5rem;
    }
    
    .osint-subtitle {
        font-size: 1.2rem;
        color: #a3a3a3;
        font-weight: 400;
    }
    
    /* Results grid layout */
    .results-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 2rem;
        margin-top: 2rem;
    }
    
    /* Metric cards */
    .metric-card {
        background: linear-gradient(145deg, #1e1e3f 0%, #2a2a4a 100%);
        border: 1px solid rgba(79, 70, 229, 0.3);
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        transition: all 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: rgba(79, 70, 229, 0.6);
        box-shadow: 0 8px 25px rgba(79, 70, 229, 0.15);
    }
    
    .metric-value {
        font-size: 2.5rem;
        font-weight: 800;
        margin-bottom: 0.5rem;
    }
    
    .metric-label {
        font-size: 0.85rem;
        color: #a3a3a3;
        text-transform: uppercase;
        letter-spacing: 1px;
        font-weight: 600;
    }
    
    /* Profile cards */
    .profile-card {
        background: linear-gradient(145deg, #1e1e3f 0%, #252545 100%);
        border: 1px solid rgba(79, 70, 229, 0.2);
        border-radius: 12px;
        padding: 1.2rem;
        margin: 0.8rem 0;
        transition: all 0.3s ease;
    }
    
    .profile-card:hover {
        border-color: rgba(79, 70, 229, 0.5);
        transform: translateX(4px);
    }
    
    .profile-header {
        display: flex;
        align-items: center;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid rgba(79, 70, 229, 0.2);
    }
    
    .platform-icon {
        font-size: 1.5rem;
        margin-right: 0.8rem;
    }
    
    .platform-name {
        font-size: 1.1rem;
        font-weight: 600;
        color: #ffffff;
    }
    
    /* Confidence indicators */
    .confidence-high { 
        color: #10b981;
        text-shadow: 0 0 8px rgba(16, 185, 129, 0.3);
    }
    .confidence-medium { 
        color: #f59e0b;
        text-shadow: 0 0 8px rgba(245, 158, 11, 0.3);
    }
    .confidence-low { 
        color: #ef4444;
        text-shadow: 0 0 8px rgba(239, 68, 68, 0.3);
    }
    
    /* Analysis insights */
    .insight-card {
        background: linear-gradient(145deg, #1e1e3f 0%, #2a2a4a 100%);
        border: 1px solid rgba(79, 70, 229, 0.3);
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
    }
    
    .insight-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #4f46e5;
        margin-bottom: 0.8rem;
        display: flex;
        align-items: center;
    }
    
    .insight-title::before {
        content: "💡";
        margin-right: 0.5rem;
    }
    
    /* Status indicators */
    .status-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .status-analyzing {
        background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        color: white;
    }
    
    .status-complete {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white;
    }
    
    .status-ai-enabled {
        background: linear-gradient(135deg, #7c3aed 0%, #5b21b6 100%);
        color: white;
    }
    
    /* Settings panel */
    .settings-container {
        background: linear-gradient(145deg, #1e1e3f 0%, #252545 100%);
        border: 1px solid rgba(79, 70, 229, 0.3);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 2rem;
    }
    
    .settings-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin: 1rem 0;
        padding: 0.8rem;
        background: rgba(79, 70, 229, 0.1);
        border-radius: 8px;
    }
    
    /* Input styling */
    .stTextInput > div > div > input {
        background: linear-gradient(145deg, #1e1e3f 0%, #252545 100%) !important;
        color: #ffffff !important;
        border: 1px solid rgba(79, 70, 229, 0.4) !important;
        border-radius: 8px !important;
        padding: 0.8rem !important;
        font-size: 1rem !important;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #4f46e5 !important;
        box-shadow: 0 0 0 2px rgba(79, 70, 229, 0.2) !important;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 0.8rem 2rem !important;
        font-weight: 600 !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 15px rgba(79, 70, 229, 0.3) !important;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(79, 70, 229, 0.4) !important;
    }
    
    /* Sidebar content */
    .sidebar-content h1, .sidebar-content h2, .sidebar-content h3 {
        color: #ffffff !important;
    }
    
    /* Text visibility */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
    }
    
    .stMarkdown {
        color: #ffffff !important;
    }
    
    p, div, span, label {
        color: #ffffff !important;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Custom scrollbar */
    ::-webkit-scrollbar {
        width: 6px;
    }
    
    ::-webkit-scrollbar-track {
        background: rgba(255, 255, 255, 0.1);
        border-radius: 3px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        border-radius: 3px;
    }
</style>
""", unsafe_allow_html=True)

# Initialize advanced session state
if 'analysis_complete' not in st.session_state:
    st.session_state.analysis_complete = False
if 'results' not in st.session_state:
    st.session_state.results = None
if 'analysis_results' not in st.session_state:
    st.session_state.analysis_results = None
if 'llm_enabled' not in st.session_state:
    st.session_state.llm_enabled = False
if 'max_sites' not in st.session_state:
    st.session_state.max_sites = 15
if 'analysis_depth' not in st.session_state:
    st.session_state.analysis_depth = 'standard'
if 'correlation_threshold' not in st.session_state:
    st.session_state.correlation_threshold = 0.6
if 'include_metadata' not in st.session_state:
    st.session_state.include_metadata = True
if 'temporal_analysis' not in st.session_state:
    st.session_state.temporal_analysis = True
if 'image_analysis' not in st.session_state:
    st.session_state.image_analysis = False
if 'search_history' not in st.session_state:
    st.session_state.search_history = []

def animated_progress_bar(duration: int = 30):
    """Display a smooth, realistic progress bar."""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Realistic progress stages with varying speeds
    stages = [
        (0.15, "Initializing search engines..."),
        (0.35, "Searching across platforms..."),
        (0.55, "Analyzing discovered profiles..."),
        (0.75, "Extracting profile data..."),
        (0.90, "Running correlation analysis..."),
        (1.0, "Finalizing results...")
    ]
    
    start_time = time.time()
    current_stage = 0
    
    while time.time() - start_time < duration:
        elapsed = time.time() - start_time
        progress_percent = min(elapsed / duration, 1.0)
        
        # Update status based on stages
        while current_stage < len(stages) and progress_percent >= stages[current_stage][0]:
            status_text.text(stages[current_stage][1])
            current_stage += 1
        
        # Add slight randomness for realism
        actual_progress = progress_percent + (0.02 * (time.time() % 1))
        actual_progress = min(actual_progress, 1.0)
        
        progress_bar.progress(actual_progress)
        time.sleep(0.1)
    
    progress_bar.progress(1.0)
    status_text.text("Analysis complete!")
    time.sleep(0.5)
    progress_bar.empty()
    status_text.empty()

def display_confidence_score(confidence: float):
    """Display confidence score with color coding."""
    if confidence >= 0.7:
        color_class = "confidence-high"
        interpretation = "Very Likely Same Person"
    elif confidence >= 0.4:
        color_class = "confidence-medium"
        interpretation = "Possibly Related"
    else:
        color_class = "confidence-low"
        interpretation = "Unlikely Same Person"
    
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-value {color_class}">{confidence:.0%}</div>
        <div class="metric-label">Confidence Score</div>
        <div style="margin-top: 0.5rem; font-size: 1rem; color: #333;">
            {interpretation}
        </div>
    </div>
    """, unsafe_allow_html=True)

def main():
    # Professional sidebar with advanced settings
    with st.sidebar:
        st.markdown('<div class="sidebar-content">', unsafe_allow_html=True)
        
        # Sidebar header
        st.markdown("# 🧠 CognitOS")
        st.markdown("### Identity Analyzer")
        st.markdown("*Advanced OSINT Intelligence Platform*")
        st.markdown("---")
        
        # Search input
        username = st.text_input(
            "🎯 Target Username",
            placeholder="Enter username to analyze",
            help="Username to investigate across platforms"
        )
        
        # Advanced analysis settings
        st.markdown("### ⚙️ Analysis Configuration")
        
        # Analysis depth
        st.session_state.analysis_depth = st.selectbox(
            "Analysis Depth",
            options=['quick', 'standard', 'comprehensive', 'deep'],
            index=['quick', 'standard', 'comprehensive', 'deep'].index(st.session_state.analysis_depth),
            help="Determines thoroughness of investigation"
        )
        
        # Sites and timing
        st.session_state.max_sites = st.slider(
            "Platform Coverage",
            min_value=5, max_value=20, 
            value=st.session_state.max_sites,
            help="Number of platforms to investigate"
        )
        
        # Correlation settings
        st.session_state.correlation_threshold = st.slider(
            "Correlation Threshold",
            min_value=0.3, max_value=0.9, 
            value=st.session_state.correlation_threshold, 
            step=0.1,
            help="Minimum confidence for identity correlation"
        )
        
        # Advanced options
        st.markdown("### 🔬 Advanced Options")
        
        st.session_state.include_metadata = st.checkbox(
            "📊 Deep Metadata Analysis",
            value=st.session_state.include_metadata,
            help="Extract and analyze comprehensive profile metadata"
        )
        
        st.session_state.temporal_analysis = st.checkbox(
            "⏱️ Temporal Pattern Analysis",
            value=st.session_state.temporal_analysis,
            help="Analyze account creation patterns and timeline correlations"
        )
        
        st.session_state.image_analysis = st.checkbox(
            "🖼️ Image Correlation Analysis",
            value=st.session_state.image_analysis,
            help="Compare profile images and visual elements"
        )
        
        # AI Enhancement
        st.markdown("### 🤖 AI Enhancement")
        import os
        llm_available = bool(os.getenv('OPENROUTER_API_KEY') or os.getenv('GROQ_API_KEY'))
        
        if llm_available:
            st.session_state.llm_enabled = st.checkbox(
                "Enable AI Analysis",
                value=st.session_state.llm_enabled,
                help="Use large language models for enhanced correlation reasoning"
            )
            if st.session_state.llm_enabled:
                st.markdown('<span class="status-badge status-ai-enabled">AI ENABLED</span>', unsafe_allow_html=True)
        else:
            st.info("Set OPENROUTER_API_KEY or GROQ_API_KEY to enable AI analysis")
            st.session_state.llm_enabled = False
        
        # Action button
        st.markdown("---")
        search_clicked = st.button(
            "🚀 Launch Investigation",
            type="primary",
            use_container_width=True
        )
        
        # Search history
        if st.session_state.search_history:
            st.markdown("### 📚 Recent Searches")
            for search in st.session_state.search_history[-3:]:
                st.markdown(f"• `{search}`")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    # Main content area
    st.markdown('<div class="osint-header">', unsafe_allow_html=True)
    st.markdown('<div class="osint-title">CognitOS Identity Analyzer</div>', unsafe_allow_html=True)
    st.markdown('<div class="osint-subtitle">Professional OSINT Intelligence & Identity Correlation Platform</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Analysis execution
    if search_clicked and username:
        # Add to search history
        if username not in st.session_state.search_history:
            st.session_state.search_history.append(username)
            if len(st.session_state.search_history) > 10:
                st.session_state.search_history = st.session_state.search_history[-10:]
        
        st.session_state.analysis_complete = False
        
        # Analysis status indicator
        status_container = st.container()
        with status_container:
            st.markdown(f'<span class="status-badge status-analyzing">🔍 ANALYZING: {username}</span>', unsafe_allow_html=True)
        
        progress_placeholder = st.empty()
        status_placeholder = st.empty()
        
        try:
            # Step 1: Profile Discovery
            with progress_placeholder:
                animated_progress_bar(duration=10)
            
            status_placeholder.info(f"🔍 Investigating {username} across {st.session_state.max_sites} platforms...")
            
            # Determine timeout based on analysis depth
            depth_timeouts = {'quick': 10, 'standard': 15, 'comprehensive': 20, 'deep': 25}
            timeout = depth_timeouts.get(st.session_state.analysis_depth, 15)
            
            search_results = run_search(username, max_sites=st.session_state.max_sites, timeout=timeout)
            profiles = search_results.get('profiles', [])
            
            if not search_results.get('success', False):
                st.error(f"Investigation failed: {search_results.get('error', 'Unknown error')}")
                st.stop()
            
            status_placeholder.success(f"✅ Discovered {len(profiles)} profiles across platforms")
            
            if len(profiles) == 0:
                st.warning(f"No profiles found for '{username}'. Try a different username or adjust search parameters.")
                st.stop()
            
            # Step 2: Enhanced Correlation Analysis
            status_placeholder.info("🧠 Running advanced correlation analysis...")
            
            correlator = EnhancedIdentityCorrelator()
            analysis_results = correlator.correlate_profiles(profiles)
            
            # Step 3: Optional AI Enhancement
            if st.session_state.llm_enabled and len(profiles) >= 2:
                status_placeholder.info("🤖 Enhancing analysis with AI reasoning...")
                try:
                    analysis_results = analyze_with_llm(profiles, analysis_results, 'openrouter')
                    status_placeholder.success("✅ AI enhancement completed")
                except Exception as e:
                    st.warning(f"⚠️ AI analysis unavailable: {str(e)}")
            elif st.session_state.llm_enabled and len(profiles) < 2:
                status_placeholder.info("ℹ️ AI analysis requires multiple profiles for correlation")
            
            # Store results
            st.session_state.results = search_results
            st.session_state.analysis_results = analysis_results
            st.session_state.analysis_complete = True
            
            # Clear progress indicators
            progress_placeholder.empty()
            status_placeholder.empty()
            
            # Update status to complete
            status_container.empty()
            with status_container:
                st.markdown(f'<span class="status-badge status-complete">✅ INVESTIGATION COMPLETE</span>', unsafe_allow_html=True)
            
        except Exception as e:
            st.error(f"Investigation failed: {str(e)}")
            progress_placeholder.empty()
            status_placeholder.empty()
    
    # Professional Results Dashboard
    if st.session_state.analysis_complete and st.session_state.results:
        results = st.session_state.results
        analysis = st.session_state.analysis_results
        profiles = results.get('profiles', [])
        
        st.markdown("---")
        
        # Executive Summary Dashboard
        st.markdown("## 📊 Executive Intelligence Summary")
        
        # Primary metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value" style="color: #4f46e5;">{len(profiles)}</div>
                <div class="metric-label">Platforms Identified</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            confidence = analysis.get('combined_confidence_score', analysis.get('confidence_score', 0.0))
            confidence_class = "confidence-high" if confidence >= 0.7 else "confidence-medium" if confidence >= 0.4 else "confidence-low"
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value {confidence_class}">{confidence:.0%}</div>
                <div class="metric-label">Identity Confidence</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            metadata_richness = analysis.get('metadata_analysis', {}).get('data_quality_score', 0.0)
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value" style="color: #10b981;">{metadata_richness:.0%}</div>
                <div class="metric-label">Data Completeness</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            # Calculate novel OSINT insights
            unique_platforms = len(set([p['platform'] for p in profiles]))
            platform_diversity = min(unique_platforms / 10, 1.0)  # Normalize to max 10 platforms
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value" style="color: #f59e0b;">{platform_diversity:.0%}</div>
                <div class="metric-label">Digital Footprint</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("")
        
        # Novel OSINT Analytics Grid
        col_left, col_right = st.columns([1, 1])
        
        with col_left:
            # Identity Correlation Analysis
            st.markdown('<div class="insight-card">', unsafe_allow_html=True)
            st.markdown('<div class="insight-title">🧠 Identity Correlation Matrix</div>', unsafe_allow_html=True)
            
            reasoning = analysis.get('reasoning', [])
            if reasoning:
                for reason in reasoning[:4]:
                    st.markdown(f"**•** {reason}")
                
                # Show confidence breakdown by factor
                username_score = analysis.get('username_analysis', {}).get('average_similarity', 0) * 100
                metadata_score = analysis.get('metadata_analysis', {}).get('consistency_score', 0) * 100
                temporal_score = analysis.get('temporal_analysis', {}).get('correlation_score', 0) * 100
                
                st.markdown("**Correlation Factors:**")
                st.markdown(f"Username Similarity: `{username_score:.0f}%`")
                st.markdown(f"Metadata Consistency: `{metadata_score:.0f}%`") 
                st.markdown(f"Temporal Patterns: `{temporal_score:.0f}%`")
                
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Digital Footprint Analysis
            if profiles:
                st.markdown('<div class="insight-card">', unsafe_allow_html=True)
                st.markdown('<div class="insight-title">👤 Digital Persona Analysis</div>', unsafe_allow_html=True)
                
                # Platform categorization
                platform_categories = {
                    'Professional': ['LinkedIn', 'GitHub', 'StackOverflow', 'Academia.edu'],
                    'Social': ['Twitter', 'Instagram', 'Facebook', 'Reddit', 'TikTok'],
                    'Creative': ['DeviantArt', 'Behance', 'Dribbble', 'YouTube', 'Vimeo'],
                    'Gaming': ['Steam', 'Twitch', 'Discord'],
                    'Technical': ['GitLab', 'NPM', 'coder.social']
                }
                
                persona_analysis = {}
                for category, platforms in platform_categories.items():
                    count = sum(1 for p in profiles if p['platform'] in platforms)
                    if count > 0:
                        persona_analysis[category] = count
                
                if persona_analysis:
                    dominant_category = max(persona_analysis, key=persona_analysis.get)
                    st.markdown(f"**Dominant Persona**: `{dominant_category}` ({persona_analysis[dominant_category]} platforms)")
                    
                    for category, count in persona_analysis.items():
                        percentage = (count / len(profiles)) * 100
                        st.markdown(f"**{category}**: {count} platforms ({percentage:.0f}%)")
                
                # Account age analysis
                created_dates = []
                for profile in profiles:
                    metadata = profile.get('metadata', {})
                    if metadata.get('created_at'):
                        created_dates.append(metadata['created_at'])
                
                if created_dates:
                    st.markdown(f"**Account History**: {len(created_dates)} dated profiles")
                    earliest = min(created_dates)[:4] if created_dates else "Unknown"
                    st.markdown(f"**Digital Presence Since**: `{earliest}`")
                
                st.markdown('</div>', unsafe_allow_html=True)
        
        with col_right:
            # Advanced Intelligence Insights
            st.markdown('<div class="insight-card">', unsafe_allow_html=True)
            st.markdown('<div class="insight-title">🔍 Intelligence Assessment</div>', unsafe_allow_html=True)
            
            # Risk and reliability scoring
            verification_score = 0
            for profile in profiles:
                metadata = profile.get('metadata', {})
                if metadata.get('is_verified') == 'True':
                    verification_score += 1
            
            verification_rate = (verification_score / len(profiles)) * 100 if profiles else 0
            
            # OSINT Risk Assessment
            risk_factors = []
            if len(profiles) > 15:
                risk_factors.append("High digital exposure")
            if verification_rate < 20:
                risk_factors.append("Low verification rate")
            if confidence < 0.4:
                risk_factors.append("Identity correlation uncertain")
            
            reliability_score = max(0, 100 - len(risk_factors) * 20)
            
            st.markdown(f"**Intelligence Reliability**: `{reliability_score}%`")
            st.markdown(f"**Profile Verification Rate**: `{verification_rate:.0f}%`")
            st.markdown(f"**Investigation Scope**: `{len(set([p['platform'] for p in profiles]))} unique platforms`")
            
            if risk_factors:
                st.markdown("**Risk Factors Identified:**")
                for factor in risk_factors:
                    st.markdown(f"⚠️ {factor}")
            else:
                st.markdown("✅ **No significant risk factors identified**")
            
            st.markdown('</div>', unsafe_allow_html=True)
            
            # AI Enhancement Results
            llm_analysis = analysis.get('llm_analysis', {})
            if llm_analysis.get('available'):
                st.markdown('<div class="insight-card">', unsafe_allow_html=True)
                st.markdown('<div class="insight-title">🤖 AI Intelligence Enhancement</div>', unsafe_allow_html=True)
                
                st.markdown(f"**AI Assessment**: {llm_analysis.get('reasoning_summary', 'Analysis completed')}")
                
                key_evidence = llm_analysis.get('key_evidence', [])
                if key_evidence:
                    st.markdown("**AI-Identified Evidence:**")
                    for evidence in key_evidence[:3]:
                        st.markdown(f"• {evidence}")
                
                verification_suggestions = llm_analysis.get('verification_suggestions', [])
                if verification_suggestions:
                    st.markdown("**Recommended Verification Steps:**")
                    for suggestion in verification_suggestions[:2]:
                        st.markdown(f"→ {suggestion}")
                
                st.markdown('</div>', unsafe_allow_html=True)
        
        # Detailed Profile Intelligence
        st.markdown("---")
        st.markdown("## 🗂️ Detailed Profile Intelligence")
        
        if profiles:
            # Profile overview tabs
            profile_tabs = st.tabs(["📊 Overview", "🔍 Detailed Profiles", "📈 Analytics"])
            
            with profile_tabs[0]:
                # Platform distribution
                platform_count = {}
                for profile in profiles:
                    platform_count[profile['platform']] = platform_count.get(profile['platform'], 0) + 1
                
                st.markdown("**Platform Distribution:**")
                for platform, count in sorted(platform_count.items(), key=lambda x: x[1], reverse=True)[:8]:
                    platform_icons = {
                        'GitHub': '💻', 'Instagram': '📸', 'Twitter': '🐦', 'Facebook': '📘',
                        'LinkedIn': '💼', 'YouTube': '🎥', 'TikTok': '🎵', 'Reddit': '🤖',
                        'Wikipedia': '📚', 'Medium': '📝', 'DeviantArt': '🎨', 'Steam': '🎮',
                        'Twitch': '🎮', 'GitLab': '🔧', 'Behance': '🎨', 'Pinterest': '📌',
                        'Vimeo': '🎬', 'Spotify': '🎶', 'Flickr': '📷'
                    }
                    icon = platform_icons.get(platform, '🌐')
                    st.markdown(f"{icon} **{platform}**: {count} profile(s)")
                
            with profile_tabs[1]:
                for i, profile in enumerate(profiles[:12], 1):
                    metadata = profile.get('metadata', {})
                    
                    st.markdown('<div class="profile-card">', unsafe_allow_html=True)
                    
                    # Profile header
                    platform_icons = {
                        'GitHub': '💻', 'Instagram': '📸', 'Twitter': '🐦', 'Facebook': '📘',
                        'LinkedIn': '💼', 'YouTube': '🎥', 'TikTok': '🎵', 'Reddit': '🤖',
                        'Wikipedia': '📚', 'Medium': '📝', 'DeviantArt': '🎨', 'Steam': '🎮',
                        'Twitch': '🎮', 'GitLab': '🔧', 'Behance': '🎨', 'Pinterest': '📌',
                        'Vimeo': '🎬', 'Spotify': '🎶', 'Flickr': '📷', 'WordPressOrg': '📰'
                    }
                    platform_icon = platform_icons.get(profile['platform'], '🌐')
                    
                    st.markdown(f'<div class="profile-header">', unsafe_allow_html=True)
                    st.markdown(f'<span class="platform-icon">{platform_icon}</span>', unsafe_allow_html=True)
                    st.markdown(f'<span class="platform-name">{profile["platform"]}</span>', unsafe_allow_html=True)
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                    # Profile details
                    st.markdown(f"**🔗 Profile**: [{profile['username']}]({profile['url']})")
                    
                    # Organized metadata display
                    detail_col1, detail_col2 = st.columns([1, 1])
                    
                    with detail_col1:
                        if metadata.get('display_name') or metadata.get('fullname'):
                            name = metadata.get('display_name') or metadata.get('fullname')
                            st.markdown(f"**👤 Display Name**: {name}")
                        
                        if metadata.get('created_at'):
                            date = metadata['created_at'][:10] if len(metadata['created_at']) > 10 else metadata['created_at']
                            st.markdown(f"**📅 Account Created**: {date}")
                        
                        if metadata.get('location'):
                            st.markdown(f"**📍 Location**: {metadata['location']}")
                        
                        if metadata.get('user_id') or metadata.get('uid'):
                            uid = metadata.get('user_id') or metadata.get('uid')
                            st.markdown(f"**🆔 User ID**: `{uid}`")
                    
                    with detail_col2:
                        if metadata.get('follower_count'):
                            st.markdown(f"**👥 Followers**: {metadata['follower_count']}")
                        if metadata.get('following_count'):
                            st.markdown(f"**➡️ Following**: {metadata['following_count']}")
                        
                        if metadata.get('is_verified'):
                            verification = "✅ Verified" if metadata['is_verified'] == 'True' else "❌ Not Verified"
                            st.markdown(f"**🔐 Status**: {verification}")
                        
                        if metadata.get('tags'):
                            tags = metadata['tags'][:4]
                            tag_str = ' '.join([f"`{tag}`" for tag in tags])
                            st.markdown(f"**🏷️ Categories**: {tag_str}")
                    
                    if metadata.get('bio'):
                        bio_text = metadata['bio'][:200] + ('...' if len(metadata['bio']) > 200 else '')
                        st.markdown(f"**📝 Biography**: *{bio_text}*")
                    
                    # Profile image
                    if metadata.get('profile_image') or metadata.get('image'):
                        image_url = metadata.get('profile_image') or metadata.get('image')
                        try:
                            st.image(image_url, width=100, caption=f"{profile['platform']} Profile Image")
                        except:
                            st.markdown("🖼️ *Profile image unavailable*")
                    
                    st.markdown('</div>', unsafe_allow_html=True)
                
                if len(profiles) > 12:
                    st.info(f"📊 Displaying 12 of {len(profiles)} discovered profiles. Analysis includes all profiles.")
            
            with profile_tabs[2]:
                # Advanced analytics
                st.markdown("### 📈 Profile Analytics")
                
                # Account age distribution
                ages = []
                for profile in profiles:
                    metadata = profile.get('metadata', {})
                    if metadata.get('created_at'):
                        try:
                            year = int(metadata['created_at'][:4])
                            ages.append(2024 - year)
                        except:
                            pass
                
                if ages:
                    avg_age = sum(ages) / len(ages)
                    st.markdown(f"**Average Account Age**: {avg_age:.1f} years")
                    st.markdown(f"**Oldest Account**: {max(ages)} years old")
                    st.markdown(f"**Newest Account**: {min(ages)} years old")
                
                # Metadata completeness
                total_fields = len(profiles) * 10  # Assuming 10 key metadata fields
                filled_fields = 0
                for profile in profiles:
                    metadata = profile.get('metadata', {})
                    filled_fields += sum(1 for key in ['display_name', 'created_at', 'location', 'bio', 'follower_count', 'following_count', 'profile_image', 'user_id', 'tags', 'is_verified'] if metadata.get(key))
                
                completeness = (filled_fields / total_fields) * 100 if total_fields > 0 else 0
                st.markdown(f"**Metadata Completeness**: {completeness:.1f}%")

if __name__ == "__main__":
    main()