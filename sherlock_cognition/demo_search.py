#!/usr/bin/env python3
"""
Demo script to showcase Sherlock-Cognition OSINT system capabilities.
This script demonstrates the complete pipeline with the 'umd' username.
"""

import sys
import os
import logging
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent / 'src'
sys.path.append(str(src_path))

from sherlock_integration import SherlockRunner
from correlation_engine import ProfileExtractor, IdentityCorrelator
from llm_integration import LLMAnalyzer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_demo(username: str = "umd", max_profiles: int = 10):
    """Run a complete demonstration of the OSINT system."""
    
    print("=" * 60)
    print("🕵️  Sherlock-Cognition OSINT Demo")
    print("=" * 60)
    print(f"Target Username: {username}")
    print(f"Max Profiles: {max_profiles}")
    print()
    
    try:
        # Step 1: Initialize Sherlock
        print("🔍 Step 1: Initializing Sherlock integration...")
        runner = SherlockRunner(timeout=60)
        print(f"✅ Sherlock installation found: {runner.sherlock_path}")
        print(f"✅ Supported sites: {runner.get_site_count()}")
        print()
        
        # Step 2: Search for profiles
        print("🔍 Step 2: Searching for profiles...")
        search_results = runner.run_search(username, max_sites=max_profiles)
        profiles = search_results.get('profiles', [])
        
        print(f"✅ Found {len(profiles)} profiles")
        print()
        
        if not profiles:
            print("❌ No profiles found. Try a different username.")
            return
        
        # Show discovered profiles
        print("📱 Discovered Profiles:")
        for i, profile in enumerate(profiles[:10], 1):
            print(f"{i:2d}. {profile['platform']:15} - {profile['url']}")
        
        if len(profiles) > 10:
            print(f"    ... and {len(profiles) - 10} more profiles")
        print()
        
        # Step 3: Extract profile details (for first few)
        print("📝 Step 3: Extracting profile details...")
        extractor = ProfileExtractor(timeout=5, delay=0.5)
        enhanced_profiles = extractor.extract_profile_details(profiles[:5])  # Limit for demo
        cleaned_profiles = extractor.clean_and_normalize_profiles(enhanced_profiles)
        
        profiles_with_data = [p for p in cleaned_profiles if p.get('bio') or p.get('location')]
        print(f"✅ Enhanced {len(cleaned_profiles)} profiles")
        print(f"✅ {len(profiles_with_data)} profiles have additional data")
        print()
        
        # Show enhanced profile examples
        if profiles_with_data:
            print("🔍 Enhanced Profile Examples:")
            for profile in profiles_with_data[:3]:
                print(f"Platform: {profile['platform']}")
                if profile.get('bio'):
                    print(f"  Bio: {profile['bio'][:100]}...")
                if profile.get('location'):
                    print(f"  Location: {profile['location']}")
                if profile.get('display_name'):
                    print(f"  Name: {profile['display_name']}")
                print()
        
        # Step 4: Correlation analysis
        if len(cleaned_profiles) >= 2:
            print("🧠 Step 4: Running correlation analysis...")
            correlator = IdentityCorrelator()
            correlation_results = correlator.correlate_profiles(cleaned_profiles)
            
            confidence = correlation_results['confidence_score']
            strength = correlation_results['correlation_strength']
            
            print(f"✅ Correlation confidence: {confidence:.1%}")
            print(f"✅ Correlation strength: {strength}")
            print()
            
            # Show reasoning
            if correlation_results.get('reasoning'):
                print("🔍 Key Evidence:")
                for reason in correlation_results['reasoning'][:5]:
                    print(f"  • {reason}")
                print()
            
            # Show conflicts
            if correlation_results.get('potential_conflicts'):
                print("⚠️ Potential Conflicts:")
                for conflict in correlation_results['potential_conflicts'][:3]:
                    print(f"  • {conflict}")
                print()
            
            # Step 5: LLM Analysis (if available)
            print("🤖 Step 5: Attempting AI analysis...")
            try:
                analyzer = LLMAnalyzer(provider='openrouter')
                final_results = analyzer.analyze_correlation(cleaned_profiles, correlation_results)
                
                print("✅ AI analysis completed")
                
                llm_confidence = final_results.get('combined_confidence_score', confidence)
                print(f"✅ Combined confidence: {llm_confidence:.1%}")
                
                if final_results.get('llm_analysis', {}).get('analysis_summary'):
                    print(f"🤖 AI Summary: {final_results['llm_analysis']['analysis_summary']}")
                
            except Exception as e:
                print(f"⚠️ AI analysis unavailable: {e}")
                final_results = correlation_results
            
        else:
            print("⚠️ Step 4: Not enough profiles for correlation analysis")
            final_results = {'confidence_score': 0.0}
        
        # Final summary
        print()
        print("=" * 60)
        print("📊 ANALYSIS SUMMARY")
        print("=" * 60)
        print(f"Username: {username}")
        print(f"Profiles Found: {len(profiles)}")
        print(f"Profiles Enhanced: {len(cleaned_profiles)}")
        if len(cleaned_profiles) >= 2:
            final_confidence = final_results.get('combined_confidence_score', final_results.get('confidence_score', 0))
            print(f"Identity Confidence: {final_confidence:.1%}")
            
            if final_confidence >= 0.8:
                print("🎯 Result: Very likely same person")
            elif final_confidence >= 0.6:
                print("🎯 Result: Possibly same person")
            elif final_confidence >= 0.4:
                print("🎯 Result: Uncertain correlation")
            else:
                print("🎯 Result: Unlikely same person")
        else:
            print("🎯 Result: Insufficient data for correlation")
        
        print()
        print("✅ Demo completed successfully!")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Sherlock-Cognition OSINT Demo")
    parser.add_argument("username", nargs="?", default="umd", 
                       help="Username to analyze (default: umd)")
    parser.add_argument("--max-profiles", type=int, default=10,
                       help="Maximum profiles to analyze (default: 10)")
    
    args = parser.parse_args()
    
    run_demo(args.username, args.max_profiles)