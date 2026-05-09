#!/usr/bin/env python3
"""
Simple test script for the clean Identity Analyzer system.
"""

import sys
import os
import asyncio
import logging
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent / 'src'
sys.path.append(str(src_path))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_imports():
    """Test if all modules can be imported."""
    print("🔍 Testing imports...")
    
    try:
        from similarity_analyzer import SimilarityAnalyzer
        print("✅ SimilarityAnalyzer imported successfully")
    except Exception as e:
        print(f"❌ SimilarityAnalyzer import failed: {e}")
        return False
    
    try:
        from correlation_engine import ProfileExtractor, IdentityCorrelator
        print("✅ Correlation engine imported successfully")
    except Exception as e:
        print(f"❌ Correlation engine import failed: {e}")
        return False
    
    try:
        from maigret_runner import MaigretRunner, run_search
        print("✅ MaigretRunner imported successfully")
    except Exception as e:
        print(f"❌ MaigretRunner import failed: {e}")
        return False
    
    return True


def test_similarity_analyzer():
    """Test the similarity analyzer with sample data."""
    print("\n🔍 Testing SimilarityAnalyzer...")
    
    try:
        from similarity_analyzer import SimilarityAnalyzer
        
        analyzer = SimilarityAnalyzer()
        
        # Test with sample profiles
        sample_profiles = [
            {
                'platform': 'GitHub',
                'username': 'john_doe',
                'url': 'https://github.com/john_doe',
                'bio': 'Software engineer interested in AI and machine learning',
                'location': 'San Francisco, CA'
            },
            {
                'platform': 'Twitter',
                'username': 'johndoe123',
                'url': 'https://twitter.com/johndoe123',
                'bio': 'Software developer working on ML projects',
                'location': 'San Francisco, California'
            }
        ]
        
        results = analyzer.analyze_profiles(sample_profiles)
        
        print(f"✅ Analysis completed")
        print(f"✅ Confidence: {results['confidence']:.1%}")
        print(f"✅ Same person: {results['likely_same_person']}")
        
        return True
        
    except Exception as e:
        print(f"❌ SimilarityAnalyzer test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_correlation_engine():
    """Test the correlation engine."""
    print("\n🔍 Testing Correlation Engine...")
    
    try:
        from correlation_engine import ProfileExtractor, IdentityCorrelator
        
        # Test ProfileExtractor
        extractor = ProfileExtractor()
        print("✅ ProfileExtractor created successfully")
        
        # Test IdentityCorrelator
        correlator = IdentityCorrelator()
        print("✅ IdentityCorrelator created successfully")
        
        # Test with sample profiles
        sample_profiles = [
            {
                'platform': 'Platform1',
                'username': 'testuser',
                'url': 'https://platform1.com/testuser',
                'bio': 'Test bio content',
                'location': 'Test City'
            },
            {
                'platform': 'Platform2',
                'username': 'test_user',
                'url': 'https://platform2.com/test_user',
                'bio': 'Similar test bio content',
                'location': 'Test City'
            }
        ]
        
        results = correlator.correlate_profiles(sample_profiles)
        
        print(f"✅ Correlation completed")
        print(f"✅ Confidence: {results['confidence_score']:.1%}")
        print(f"✅ Strength: {results['correlation_strength']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Correlation engine test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_maigret_integration():
    """Test Maigret integration."""
    print("\n🔍 Testing Maigret Integration...")
    
    try:
        from maigret_runner import MaigretRunner
        
        runner = MaigretRunner()
        print(f"✅ MaigretRunner created successfully")
        print(f"✅ Site count: {runner.get_site_count()}")
        print(f"✅ Top sites: {runner.get_top_sites(5)}")
        
        # Test search with a simple username (limit to 3 sites for speed)
        print("✅ Running quick search test...")
        results = await runner.search_username("test", max_sites=3)
        
        print(f"✅ Search completed")
        print(f"✅ Success: {results['success']}")
        print(f"✅ Sites checked: {results['sites_checked']}")
        print(f"✅ Profiles found: {results['total_found']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Maigret integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def run_all_tests():
    """Run all tests."""
    print("=" * 60)
    print("🧪 Identity Analyzer System Tests")
    print("=" * 60)
    
    tests_passed = 0
    total_tests = 4
    
    # Test imports
    if test_imports():
        tests_passed += 1
    
    # Test similarity analyzer
    if test_similarity_analyzer():
        tests_passed += 1
    
    # Test correlation engine
    if test_correlation_engine():
        tests_passed += 1
    
    # Test Maigret integration
    if await test_maigret_integration():
        tests_passed += 1
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("🎉 All tests passed! System is ready.")
        return True
    else:
        print("❌ Some tests failed. Check logs above.")
        return False


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)