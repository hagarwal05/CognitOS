import json
import logging
import os
import re
from typing import Dict, List, Any, Optional
import requests
from pathlib import Path


class LLMAnalyzer:
    """
    Professional LLM integration for identity correlation analysis.
    Supports OpenRouter, Groq, and Together.ai for cost-effective analysis.
    """
    
    def __init__(self, provider: str = 'openrouter', model: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        self.provider = provider.lower()
        
        # Default models for each provider (prioritize free/cheap options)
        self.default_models = {
            'openrouter': 'meta-llama/llama-3.1-8b-instruct:free',
            'groq': 'llama3-8b-8192',
            'together': 'meta-llama/Llama-2-7b-chat-hf'
        }
        
        self.model = model or self.default_models.get(self.provider, 'gpt-3.5-turbo')
        self.api_key = self._get_api_key()
        
        if not self.api_key:
            raise ValueError(f"No API key found for {provider}. Set environment variable.")
    
    def _get_api_key(self) -> Optional[str]:
        """Get API key for the selected provider."""
        env_vars = {
            'openrouter': 'OPENROUTER_API_KEY',
            'groq': 'GROQ_API_KEY',
            'together': 'TOGETHER_API_KEY',
            'openai': 'OPENAI_API_KEY'
        }
        
        env_var = env_vars.get(self.provider)
        if env_var:
            return os.getenv(env_var)
        return None
    
    def analyze_identity_correlation(self, profiles: List[Dict[str, Any]], 
                                   correlation_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform AI-powered analysis of identity correlation.
        
        Args:
            profiles: List of profile dictionaries with metadata
            correlation_results: Results from algorithmic correlation analysis
            
        Returns:
            Enhanced correlation analysis with LLM insights
        """
        try:
            self.logger.info(f"Starting LLM analysis with {self.provider} ({self.model})")
            
            # Prepare data for LLM analysis
            analysis_prompt = self._build_analysis_prompt(profiles, correlation_results)
            
            # Get LLM response
            llm_response = self._query_llm(analysis_prompt)
            
            # Parse LLM response
            llm_analysis = self._parse_llm_response(llm_response)
            
            # Combine with algorithmic results
            combined_results = self._combine_analyses(correlation_results, llm_analysis)
            
            self.logger.info("LLM analysis completed successfully")
            return combined_results
            
        except Exception as e:
            self.logger.error(f"LLM analysis failed: {e}")
            # Return original results with error note
            correlation_results['llm_analysis'] = {
                'available': False,
                'error': str(e),
                'fallback_used': True
            }
            return correlation_results
    
    def _build_analysis_prompt(self, profiles: List[Dict[str, Any]], 
                              correlation_results: Dict[str, Any]) -> str:
        """Build comprehensive prompt for LLM analysis."""
        
        # Summarize profiles for LLM
        profile_summaries = []
        for i, profile in enumerate(profiles, 1):
            metadata = profile.get('metadata', {})
            summary = f"""
Profile {i} - {profile.get('platform', 'Unknown')}:
- Username: {profile.get('username', 'N/A')}
- URL: {profile.get('url', 'N/A')}
- Display Name: {metadata.get('display_name', 'N/A')}
- Bio/Description: {metadata.get('bio', 'N/A')}
- Location: {metadata.get('location', 'N/A')}
- Profile Image: {metadata.get('profile_image', 'N/A')}
- Created: {metadata.get('created_at', 'N/A')}
- Followers: {metadata.get('follower_count', 'N/A')}
- Following: {metadata.get('following_count', 'N/A')}
- Platform Tags: {', '.join(metadata.get('tags', []))}
"""
            profile_summaries.append(summary.strip())
        
        # Summarize algorithmic results
        algo_confidence = correlation_results.get('confidence_score', 0.0)
        algo_reasoning = correlation_results.get('reasoning', [])
        conflicts = correlation_results.get('potential_conflicts', [])
        
        prompt = f"""You are an expert OSINT analyst specializing in digital identity correlation. Analyze the following social media profiles to determine if they likely belong to the same person.

PROFILES TO ANALYZE:
{chr(10).join(profile_summaries)}

ALGORITHMIC ANALYSIS RESULTS:
- Confidence Score: {algo_confidence:.1%}
- Key Findings: {'; '.join(algo_reasoning[:5])}
- Potential Conflicts: {'; '.join(conflicts[:3]) if conflicts else 'None detected'}

ANALYSIS INSTRUCTIONS:
1. Examine username patterns, variations, and transformations
2. Compare biographical information, interests, and personal details
3. Analyze temporal patterns (account creation dates, activity timelines)
4. Assess visual consistency (profile images, Gravatar hashes)
5. Evaluate social engagement patterns and network characteristics
6. Consider platform-specific context and usage patterns

RESPONSE FORMAT (JSON):
{{
    "likelihood_same_person": "very_likely|likely|possible|unlikely|very_unlikely",
    "confidence_percentage": 85,
    "key_evidence": [
        "List of 3-5 strongest pieces of evidence supporting correlation",
        "Include specific details from the profiles"
    ],
    "contradictions": [
        "List of any conflicting information that suggests different people",
        "Be specific about what conflicts and why"
    ],
    "reasoning_summary": "2-3 sentence summary of your overall assessment",
    "additional_verification_suggestions": [
        "Suggest 2-3 additional verification methods or data points to investigate"
    ],
    "risk_assessment": "high|medium|low confidence in this correlation analysis"
}}

Provide thorough, evidence-based analysis. Consider both supporting and contradicting evidence. Be specific about details that led to your conclusions."""

        return prompt
    
    def _query_llm(self, prompt: str) -> str:
        """Send prompt to LLM and get response."""
        try:
            if self.provider == 'openrouter':
                return self._query_openrouter(prompt)
            elif self.provider == 'groq':
                return self._query_groq(prompt)
            elif self.provider == 'together':
                return self._query_together(prompt)
            elif self.provider == 'openai':
                return self._query_openai(prompt)
            else:
                raise ValueError(f"Unsupported provider: {self.provider}")
                
        except Exception as e:
            self.logger.error(f"LLM query failed: {e}")
            raise
    
    def _query_openrouter(self, prompt: str) -> str:
        """Query OpenRouter API."""
        url = "https://openrouter.ai/api/v1/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1500,
            "temperature": 0.1  # Low temperature for analytical tasks
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        return result['choices'][0]['message']['content']
    
    def _query_groq(self, prompt: str) -> str:
        """Query Groq API."""
        url = "https://api.groq.com/openai/v1/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1500,
            "temperature": 0.1
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        return result['choices'][0]['message']['content']
    
    def _query_together(self, prompt: str) -> str:
        """Query Together.ai API."""
        url = "https://api.together.xyz/inference"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "prompt": prompt,
            "max_tokens": 1500,
            "temperature": 0.1
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        return result['output']['choices'][0]['text']
    
    def _query_openai(self, prompt: str) -> str:
        """Query OpenAI API."""
        url = "https://api.openai.com/v1/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1500,
            "temperature": 0.1
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        return result['choices'][0]['message']['content']
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM response and extract structured analysis."""
        try:
            # Try to extract JSON from the response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                parsed = json.loads(json_str)
                
                # Validate required fields
                required_fields = ['likelihood_same_person', 'confidence_percentage', 'key_evidence']
                if all(field in parsed for field in required_fields):
                    return parsed
            
            # Fallback: parse manually
            return self._manual_parse_response(response)
            
        except Exception as e:
            self.logger.warning(f"Failed to parse LLM response: {e}")
            return self._manual_parse_response(response)
    
    def _manual_parse_response(self, response: str) -> Dict[str, Any]:
        """Manually parse LLM response when JSON parsing fails."""
        # Extract confidence if mentioned
        confidence_match = re.search(r'(\d{1,3})%', response)
        confidence = int(confidence_match.group(1)) if confidence_match else 50
        
        # Determine likelihood from keywords
        response_lower = response.lower()
        if any(phrase in response_lower for phrase in ['very likely', 'highly likely', 'definitely']):
            likelihood = 'very_likely'
        elif any(phrase in response_lower for phrase in ['likely', 'probable']):
            likelihood = 'likely'
        elif any(phrase in response_lower for phrase in ['possible', 'maybe', 'uncertain']):
            likelihood = 'possible'
        elif any(phrase in response_lower for phrase in ['unlikely', 'improbable']):
            likelihood = 'unlikely'
        else:
            likelihood = 'possible'
        
        return {
            'likelihood_same_person': likelihood,
            'confidence_percentage': confidence,
            'key_evidence': [response[:200] + "..." if len(response) > 200 else response],
            'contradictions': [],
            'reasoning_summary': "LLM analysis completed with manual parsing",
            'additional_verification_suggestions': ["Manual verification recommended"],
            'risk_assessment': 'medium'
        }
    
    def _combine_analyses(self, correlation_results: Dict[str, Any], 
                         llm_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Combine algorithmic and LLM analysis results."""
        
        # Convert LLM likelihood to confidence score
        likelihood_map = {
            'very_likely': 0.9,
            'likely': 0.75,
            'possible': 0.5,
            'unlikely': 0.25,
            'very_unlikely': 0.1
        }
        
        llm_confidence = likelihood_map.get(
            llm_analysis.get('likelihood_same_person', 'possible'), 
            llm_analysis.get('confidence_percentage', 50) / 100.0
        )
        
        # Weighted combination (70% algorithmic, 30% LLM)
        algo_confidence = correlation_results.get('confidence_score', 0.0)
        combined_confidence = (algo_confidence * 0.7) + (llm_confidence * 0.3)
        
        # Create enhanced results
        enhanced_results = correlation_results.copy()
        enhanced_results.update({
            'combined_confidence_score': round(combined_confidence, 3),
            'llm_analysis': {
                'available': True,
                'provider': self.provider,
                'model': self.model,
                'likelihood_assessment': llm_analysis.get('likelihood_same_person', 'unknown'),
                'llm_confidence': llm_confidence,
                'key_evidence': llm_analysis.get('key_evidence', []),
                'contradictions': llm_analysis.get('contradictions', []),
                'reasoning_summary': llm_analysis.get('reasoning_summary', ''),
                'verification_suggestions': llm_analysis.get('additional_verification_suggestions', []),
                'risk_assessment': llm_analysis.get('risk_assessment', 'medium')
            },
            'final_assessment': {
                'confidence_score': combined_confidence,
                'likely_same_person': combined_confidence >= 0.6,
                'assessment_quality': 'high' if combined_confidence > 0.7 or combined_confidence < 0.3 else 'medium',
                'recommendation': self._generate_final_recommendation(combined_confidence, llm_analysis)
            }
        })
        
        return enhanced_results
    
    def _generate_final_recommendation(self, confidence: float, 
                                     llm_analysis: Dict[str, Any]) -> str:
        """Generate final recommendation based on combined analysis."""
        
        risk_level = llm_analysis.get('risk_assessment', 'medium')
        
        if confidence >= 0.8:
            if risk_level == 'high':
                return "Very high confidence correlation. Suitable for most use cases with appropriate documentation."
            else:
                return "Strong correlation detected. High confidence that profiles belong to the same person."
        
        elif confidence >= 0.6:
            return "Good correlation evidence. Probably the same person, but additional verification recommended for critical decisions."
        
        elif confidence >= 0.4:
            return "Moderate correlation. Some evidence suggests same person, but significant uncertainty remains."
        
        elif confidence >= 0.2:
            return "Weak correlation. Limited evidence suggests these may be different people."
        
        else:
            return "Very low correlation. Profiles likely belong to different individuals."


# Utility function for easy integration
def analyze_with_llm(profiles: List[Dict[str, Any]], correlation_results: Dict[str, Any], 
                    provider: str = 'openrouter') -> Dict[str, Any]:
    """
    Convenience function for LLM analysis.
    
    Args:
        profiles: List of profile dictionaries
        correlation_results: Algorithmic correlation results
        provider: LLM provider ('openrouter', 'groq', 'together', 'openai')
        
    Returns:
        Enhanced correlation results with LLM analysis
    """
    try:
        analyzer = LLMAnalyzer(provider=provider)
        return analyzer.analyze_identity_correlation(profiles, correlation_results)
    except Exception as e:
        # Return original results if LLM analysis fails
        correlation_results['llm_analysis'] = {
            'available': False,
            'error': str(e),
            'fallback_used': True
        }
        return correlation_results