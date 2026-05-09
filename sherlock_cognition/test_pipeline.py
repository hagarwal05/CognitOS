#!/usr/bin/env python3
"""
End-to-end pipeline test for Maigret-Cognition system.
Tests all components individually and as an integrated system.
"""

import sys
import os
import logging
from pathlib import Path
from typing import Dict, Any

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


def test_sherlock_integration():
    """Test Sherlock integration module."""
    logger.info("Testing Sherlock integration...")
    
    try:
        runner = SherlockRunner(timeout=60)
        
        # Test Sherlock path detection
        sherlock_path = runner.sherlock_path
        logger.info(f"Sherlock path: {sherlock_path}")
        
        # Test supported sites count
        site_count = runner.get_site_count()
        logger.info(f"Supported sites: {site_count}")
        
        # Test with a mock/sample username (not real person)
        # Using a clearly fictional username for testing
        test_username = "testuser12345nonexistent"
        
        logger.info(f"Testing search with fictional username: {test_username}")
        results = runner.run_search(test_username, max_sites=10)
        
        logger.info(f"Search completed. Found {results['total_found']} profiles")
        logger.info(f"Return code: {results['metadata']['sherlock_return_code']}")
        
        return {
            'success': True,
            'sherlock_path': str(sherlock_path),
            'supported_sites': site_count,
            'search_completed': True,
            'profiles_found': results['total_found']
        }
        
    except Exception as e:
        logger.error(f"Sherlock integration test failed: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def test_profile_extraction():
    """Test profile extraction module."""
    logger.info("Testing profile extraction...")
    
    try:
        extractor = ProfileExtractor(timeout=5, delay=0.1)
        
        # Test with mock profile data
        mock_profiles = [
            {
                'platform': 'GitHub',
                'username': 'octocat',
                'url': 'https://github.com/octocat',
                'bio': None,
                'location': None,
                'profile_image_url': None
            }
        ]
        
        # Test extraction (this will try to fetch real GitHub page)
        logger.info("Testing profile enhancement...")
        enhanced = extractor.extract_profile_details(mock_profiles)
        cleaned = extractor.clean_and_normalize_profiles(enhanced)
        
        logger.info(f"Enhanced {len(enhanced)} profiles")
        logger.info(f"Profile data: {cleaned[0] if cleaned else 'No data'}")
        
        return {
            'success': True,
            'profiles_enhanced': len(enhanced),
            'extraction_worked': bool(cleaned and cleaned[0].get('bio'))
        }
        
    except Exception as e:
        logger.error(f"Profile extraction test failed: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def test_identity_correlation():
    """Test identity correlation engine."""
    logger.info("Testing identity correlation engine...")
    
    try:
        correlator = IdentityCorrelator()
        
        # Test with mock similar profiles
        mock_profiles = [
            {
                'platform': 'GitHub',
                'username': 'john_doe',
                'bio': 'Software engineer interested in cybersecurity and machine learning',
                'location': 'San Francisco, CA',
                'display_name': 'John Doe',
                'url': 'https://github.com/john_doe'
            },
            {
                'platform': 'Twitter',
                'username': 'johndoe123',
                'bio': 'Cybersecurity enthusiast, ML researcher, based in SF',
                'location': 'San Francisco',
                'display_name': 'John D.',
                'url': 'https://twitter.com/johndoe123'
            },
            {
                'platform': 'LinkedIn',
                'username': 'john-doe-engineer',
                'bio': 'Senior Software Engineer specializing in cybersecurity',
                'location': 'San Francisco Bay Area',
                'display_name': 'John Doe',
                'url': 'https://linkedin.com/in/john-doe-engineer'
            }
        ]
        
        logger.info("Running correlation analysis...")
        correlation_results = correlator.correlate_profiles(mock_profiles)
        
        confidence = correlation_results['confidence_score']
        strength = correlation_results['correlation_strength']
        
        logger.info(f"Correlation confidence: {confidence}")
        logger.info(f"Correlation strength: {strength}")
        logger.info(f"Reasoning: {correlation_results['reasoning']}")
        
        return {
            'success': True,
            'confidence_score': confidence,
            'correlation_strength': strength,
            'reasoning_items': len(correlation_results['reasoning'])
        }
        
    except Exception as e:
        logger.error(f"Identity correlation test failed: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def test_llm_integration():
    """Test LLM integration module."""
    logger.info("Testing LLM integration...")
    
    try:
        # Check if API key is available
        providers_to_test = ['openrouter', 'groq', 'together']
        
        for provider in providers_to_test:
            try:
                analyzer = LLMAnalyzer(provider=provider)
                connection_test = analyzer.test_connection()
                
                if connection_test['connected']:
                    logger.info(f"LLM {provider} connection successful")
                    
                    # Test with mock data
                    mock_profiles = [
                        {
                            'platform': 'GitHub',
                            'username': 'testuser',
                            'bio': 'Software developer',
                            'location': 'New York',
                            'display_name': 'Test User'
                        }
                    ]
                    
                    mock_correlation = {
                        'confidence_score': 0.75,
                        'reasoning': ['Similar usernames', 'Same location'],
                        'correlation_strength': 'strong'
                    }
                    
                    logger.info(f"Testing {provider} analysis...")
                    analysis = analyzer.analyze_correlation(mock_profiles, mock_correlation)
                    
                    return {
                        'success': True,
                        'provider': provider,
                        'llm_confidence': analysis.get('combined_confidence_score'),
                        'has_llm_analysis': 'llm_analysis' in analysis
                    }
                
                else:
                    logger.warning(f"LLM {provider} connection failed: {connection_test.get('error')}")
            
            except Exception as e:
                logger.warning(f"LLM {provider} test failed: {e}")
        
        # If no providers work
        return {
            'success': False,
            'error': 'No LLM providers available (API keys not configured)'
        }
        
    except Exception as e:
        logger.error(f"LLM integration test failed: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def test_complete_pipeline():
    """Test the complete integrated pipeline."""
    logger.info("Testing complete pipeline integration...")
    
    try:
        # Step 1: Initialize components
        runner = SherlockRunner(timeout=30)
        extractor = ProfileExtractor(timeout=5, delay=0.1)
        correlator = IdentityCorrelator()
        
        # Use a clearly fictional username
        test_username = "nonexistentuser999test"
        
        logger.info(f"Running complete pipeline for: {test_username}")
        
        # Step 2: Search for profiles
        search_results = runner.run_search(test_username, max_sites=10)
        profiles = search_results.get('profiles', [])
        
        logger.info(f"Found {len(profiles)} profiles")
        
        # Step 3: Extract details (if profiles found)
        if profiles:
            enhanced_profiles = extractor.extract_profile_details(profiles[:3])  # Limit for testing
            cleaned_profiles = extractor.clean_and_normalize_profiles(enhanced_profiles)
        else:
            # Use mock data for pipeline test
            cleaned_profiles = [
                {
                    'platform': 'MockPlatform1',
                    'username': test_username,
                    'bio': 'Test bio for correlation',
                    'location': 'Test City',
                    'display_name': 'Test User'
                },
                {
                    'platform': 'MockPlatform2',
                    'username': test_username + '123',
                    'bio': 'Another test bio for correlation analysis',
                    'location': 'Test City',
                    'display_name': 'Test User'
                }
            ]
        
        # Step 4: Correlation analysis
        correlation_results = correlator.correlate_profiles(cleaned_profiles)
        
        # Step 5: LLM analysis (if available)
        try:
            analyzer = LLMAnalyzer(provider='openrouter')
            final_results = analyzer.analyze_correlation(cleaned_profiles, correlation_results)
            used_llm = True
        except:
            final_results = correlation_results
            used_llm = False
        
        logger.info("Pipeline completed successfully!")
        logger.info(f"Final confidence: {final_results.get('combined_confidence_score', final_results.get('confidence_score'))}")
        
        return {
            'success': True,
            'profiles_processed': len(cleaned_profiles),
            'correlation_confidence': correlation_results['confidence_score'],
            'used_llm': used_llm,
            'final_confidence': final_results.get('combined_confidence_score', final_results.get('confidence_score'))
        }
        
    except Exception as e:
        logger.error(f"Complete pipeline test failed: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def run_all_tests():
    """Run all tests and report results."""
    logger.info("="*60)
    logger.info("Starting Sherlock-Cognition Pipeline Tests")
    logger.info("="*60)
    
    tests = [
        ("Sherlock Integration", test_sherlock_integration),
        ("Profile Extraction", test_profile_extraction),
        ("Identity Correlation", test_identity_correlation),
        ("LLM Integration", test_llm_integration),
        ("Complete Pipeline", test_complete_pipeline)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        logger.info(f"\n{'='*20} {test_name} {'='*20}")
        results[test_name] = test_func()
        
        if results[test_name]['success']:
            logger.info(f"✅ {test_name} PASSED")
        else:
            logger.error(f"❌ {test_name} FAILED: {results[test_name].get('error')}")
    
    # Summary
    logger.info("\n" + "="*60)
    logger.info("TEST SUMMARY")
    logger.info("="*60)
    
    passed = sum(1 for r in results.values() if r['success'])
    total = len(results)
    
    logger.info(f"Tests passed: {passed}/{total}")
    
    for test_name, result in results.items():
        status = "✅ PASS" if result['success'] else "❌ FAIL"
        logger.info(f"{status} - {test_name}")
        
        if result['success'] and test_name == "Complete Pipeline":
            logger.info(f"  Final confidence: {result.get('final_confidence', 'N/A')}")
            logger.info(f"  Used LLM: {result.get('used_llm', False)}")
    
    if passed == total:
        logger.info("\n🎉 All tests passed! System is ready for use.")
    else:
        logger.warning(f"\n⚠️ {total - passed} tests failed. Check logs above.")
    
    return results


if __name__ == "__main__":
    # Make sure we're in the right directory
    os.chdir(Path(__file__).parent)
    
    # Run all tests
    test_results = run_all_tests()
    
    # Exit with appropriate code
    all_passed = all(r['success'] for r in test_results.values())
    sys.exit(0 if all_passed else 1)