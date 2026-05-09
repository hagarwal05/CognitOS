import json
import logging
import os
from typing import Dict, List, Any, Optional
import openai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class LLMAnalyzer:
    """
    LLM-powered analysis engine for identity correlation.
    Integrates with OpenRouter, Groq, or Together.ai APIs for advanced reasoning.
    """
    
    def __init__(self, provider: str = "openrouter", model: Optional[str] = None):
        self.provider = provider.lower()
        self.logger = logging.getLogger(__name__)
        
        # Set up API configuration
        self._setup_api_config(model)
        
        # Analysis prompt templates
        self.system_prompt = """You are an expert OSINT analyst specializing in digital identity correlation. 
Your job is to analyze profile data from multiple social media platforms and determine if they likely belong to the same person.

IMPORTANT CONSTRAINTS:
- Only analyze the structured data provided
- Do not make assumptions about information not present in the data
- Focus on factual similarities and differences
- Provide clear reasoning for your conclusions
- Assign confidence scores between 0.0 and 1.0

Your analysis should consider:
1. Username patterns and similarities
2. Biographical information overlap
3. Location consistency
4. Profile metadata correlation
5. Writing style and interests (if bio text available)"""

        self.analysis_prompt = """Analyze the following profiles for identity correlation:

PROFILES DATA:
{profiles_json}

INITIAL CORRELATION SCORES:
{correlation_data}

Please provide a detailed analysis including:

1. CONFIDENCE ASSESSMENT (0.0-1.0): Overall likelihood these profiles belong to the same person
2. KEY SIMILARITIES: What evidence supports same identity?
3. POTENTIAL CONFLICTS: What evidence suggests different identities?
4. REASONING: Step-by-step logic for your conclusion
5. ADDITIONAL INSIGHTS: Any patterns or observations worth noting

Format your response as valid JSON with these keys:
- confidence_score (float)
- analysis_summary (string)
- key_similarities (list of strings)
- potential_conflicts (list of strings)
- detailed_reasoning (string)
- additional_insights (list of strings)
- recommendation (string)"""

    def _setup_api_config(self, model: Optional[str]):
        """Set up API configuration based on provider."""
        if self.provider == "openrouter":
            api_key = os.getenv("OPENROUTER_API_KEY")
            if not api_key:
                raise ValueError("OPENROUTER_API_KEY not found in environment")
            
            self.client = openai.OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key
            )
            self.model = model or os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3-8b-instruct:free")
            
        elif self.provider == "groq":
            api_key = os.getenv("GROQ_API_KEY")
            if not api_key:
                raise ValueError("GROQ_API_KEY not found in environment")
            
            self.client = openai.OpenAI(
                base_url="https://api.groq.com/openai/v1",
                api_key=api_key
            )
            self.model = model or os.getenv("GROQ_MODEL", "llama3-8b-8192")
            
        elif self.provider == "together":
            api_key = os.getenv("TOGETHER_API_KEY")
            if not api_key:
                raise ValueError("TOGETHER_API_KEY not found in environment")
                
            self.client = openai.OpenAI(
                base_url="https://api.together.xyz/v1",
                api_key=api_key
            )
            self.model = model or os.getenv("TOGETHER_MODEL", "meta-llama/Llama-2-7b-chat-hf")
            
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
        
        self.logger.info(f"Initialized LLM analyzer with {self.provider} provider, model: {self.model}")

    def analyze_correlation(self, profiles: List[Dict[str, Any]], 
                          correlation_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform LLM-powered analysis of profile correlation.
        
        Args:
            profiles: List of profile dictionaries
            correlation_data: Initial correlation analysis from IdentityCorrelator
            
        Returns:
            Enhanced analysis with LLM insights
        """
        try:
            # Prepare structured data for LLM
            structured_profiles = self._prepare_profile_data(profiles)
            
            # Format the analysis prompt
            prompt = self.analysis_prompt.format(
                profiles_json=json.dumps(structured_profiles, indent=2),
                correlation_data=json.dumps(correlation_data, indent=2)
            )
            
            # Get LLM response
            response = self._call_llm(prompt)
            
            # Parse and validate response
            llm_analysis = self._parse_llm_response(response)
            
            # Combine with original correlation data
            enhanced_analysis = self._merge_analyses(correlation_data, llm_analysis)
            
            return enhanced_analysis
            
        except Exception as e:
            self.logger.error(f"LLM analysis failed: {e}")
            return self._create_fallback_analysis(correlation_data, str(e))

    def _prepare_profile_data(self, profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Prepare profile data for LLM analysis by filtering relevant fields."""
        structured_profiles = []
        
        for i, profile in enumerate(profiles):
            structured = {
                'profile_id': i + 1,
                'platform': profile.get('platform'),
                'username': profile.get('username'),
                'display_name': profile.get('display_name'),
                'bio': profile.get('bio'),
                'location': profile.get('location'),
                'has_profile_image': bool(profile.get('profile_image_url')),
                'url': profile.get('url'),
                'metadata_available': bool(profile.get('metadata')),
                'extraction_successful': not bool(profile.get('extraction_error'))
            }
            
            # Add relevant metadata fields
            metadata = profile.get('metadata', {})
            if metadata:
                structured['page_title'] = metadata.get('title')
                structured['page_description'] = metadata.get('description')
                structured['page_language'] = metadata.get('language')
            
            structured_profiles.append(structured)
        
        return structured_profiles

    def _call_llm(self, prompt: str, max_retries: int = 3) -> str:
        """Call the LLM API with error handling and retries."""
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=2000,
                    temperature=0.1,  # Lower temperature for more consistent analysis
                    timeout=30.0
                )
                
                return response.choices[0].message.content
                
            except openai.APITimeoutError:
                self.logger.warning(f"LLM API timeout on attempt {attempt + 1}")
                if attempt == max_retries - 1:
                    raise
                    
            except openai.RateLimitError:
                self.logger.warning(f"Rate limit hit on attempt {attempt + 1}")
                import time
                time.sleep(2 ** attempt)  # Exponential backoff
                
            except Exception as e:
                self.logger.error(f"LLM API call failed on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    raise

    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """Parse and validate LLM response JSON."""
        try:
            # Try to extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                parsed = json.loads(json_str)
                
                # Validate required fields
                required_fields = [
                    'confidence_score', 'analysis_summary', 'key_similarities',
                    'potential_conflicts', 'detailed_reasoning', 'recommendation'
                ]
                
                for field in required_fields:
                    if field not in parsed:
                        self.logger.warning(f"Missing required field in LLM response: {field}")
                        parsed[field] = self._get_default_value(field)
                
                # Validate confidence score
                confidence = parsed.get('confidence_score')
                if not isinstance(confidence, (int, float)) or not (0 <= confidence <= 1):
                    self.logger.warning(f"Invalid confidence score: {confidence}")
                    parsed['confidence_score'] = 0.5
                
                return parsed
                
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse LLM JSON response: {e}")
            
        except Exception as e:
            self.logger.error(f"Error processing LLM response: {e}")
        
        # Fallback parsing
        return self._extract_fallback_analysis(response)

    def _get_default_value(self, field: str) -> Any:
        """Get default values for missing fields."""
        defaults = {
            'confidence_score': 0.5,
            'analysis_summary': 'Analysis could not be completed',
            'key_similarities': [],
            'potential_conflicts': [],
            'detailed_reasoning': 'Unable to generate detailed reasoning',
            'recommendation': 'Manual review recommended',
            'additional_insights': []
        }
        return defaults.get(field, '')

    def _extract_fallback_analysis(self, response: str) -> Dict[str, Any]:
        """Extract analysis from non-JSON LLM response as fallback."""
        analysis = {
            'confidence_score': 0.5,
            'analysis_summary': 'Fallback analysis from text response',
            'key_similarities': [],
            'potential_conflicts': [],
            'detailed_reasoning': response[:500] + '...' if len(response) > 500 else response,
            'recommendation': 'Manual review recommended',
            'additional_insights': [],
            'llm_parsing_error': True
        }
        
        # Try to extract confidence score from text
        import re
        confidence_matches = re.findall(r'confidence[:\s]*([0-9]*\.?[0-9]+)', response, re.IGNORECASE)
        if confidence_matches:
            try:
                confidence = float(confidence_matches[0])
                if 0 <= confidence <= 1:
                    analysis['confidence_score'] = confidence
                elif confidence > 1:
                    analysis['confidence_score'] = confidence / 100  # Convert percentage
            except ValueError:
                pass
        
        return analysis

    def _merge_analyses(self, correlation_data: Dict[str, Any], 
                       llm_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Merge correlation analysis with LLM insights."""
        # Combine confidence scores (weighted average)
        original_confidence = correlation_data.get('confidence_score', 0.0)
        llm_confidence = llm_analysis.get('confidence_score', 0.0)
        
        # Weight: 60% LLM, 40% original correlation
        combined_confidence = (llm_confidence * 0.6) + (original_confidence * 0.4)
        
        enhanced = correlation_data.copy()
        enhanced.update({
            'llm_analysis': llm_analysis,
            'combined_confidence_score': round(combined_confidence, 3),
            'llm_provider': self.provider,
            'llm_model': self.model,
            'analysis_summary': llm_analysis.get('analysis_summary', ''),
            'llm_reasoning': llm_analysis.get('detailed_reasoning', ''),
            'llm_similarities': llm_analysis.get('key_similarities', []),
            'llm_conflicts': llm_analysis.get('potential_conflicts', []),
            'llm_recommendation': llm_analysis.get('recommendation', ''),
            'additional_insights': llm_analysis.get('additional_insights', [])
        })
        
        # Update overall summary
        if 'summary' in enhanced:
            enhanced['summary'] = f"{enhanced['summary']} LLM analysis: {llm_analysis.get('analysis_summary', '')}"
        
        return enhanced

    def _create_fallback_analysis(self, correlation_data: Dict[str, Any], 
                                 error_message: str) -> Dict[str, Any]:
        """Create fallback analysis when LLM analysis fails."""
        fallback = correlation_data.copy()
        fallback.update({
            'llm_analysis': {
                'error': error_message,
                'confidence_score': correlation_data.get('confidence_score', 0.0),
                'analysis_summary': 'LLM analysis unavailable - using correlation engine only',
                'recommendation': 'Manual review recommended due to LLM analysis failure'
            },
            'llm_provider': self.provider,
            'llm_model': self.model,
            'llm_analysis_failed': True,
            'combined_confidence_score': correlation_data.get('confidence_score', 0.0)
        })
        
        return fallback

    def test_connection(self) -> Dict[str, Any]:
        """Test LLM API connection."""
        try:
            test_prompt = "Respond with a JSON object containing just {'status': 'connected', 'provider': '" + self.provider + "'}"
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": test_prompt}
                ],
                max_tokens=50,
                timeout=10.0
            )
            
            return {
                'connected': True,
                'provider': self.provider,
                'model': self.model,
                'response': response.choices[0].message.content
            }
            
        except Exception as e:
            return {
                'connected': False,
                'provider': self.provider,
                'model': self.model,
                'error': str(e)
            }

    def get_analysis_cost_estimate(self, num_profiles: int) -> Dict[str, Any]:
        """Estimate the cost of running analysis."""
        # Rough token estimates
        base_tokens = 1000  # System prompt + formatting
        profile_tokens = num_profiles * 200  # ~200 tokens per profile
        response_tokens = 1000  # Expected response length
        
        total_tokens = base_tokens + profile_tokens + response_tokens
        
        # Cost estimates (approximate, as of 2024)
        cost_per_1k_tokens = {
            'openrouter': 0.0001,  # Varies by model, using free tier
            'groq': 0.0001,        # Often free tier available
            'together': 0.0002     # Approximate
        }
        
        estimated_cost = (total_tokens / 1000) * cost_per_1k_tokens.get(self.provider, 0.0001)
        
        return {
            'estimated_tokens': total_tokens,
            'estimated_cost_usd': round(estimated_cost, 6),
            'provider': self.provider,
            'model': self.model,
            'free_tier_available': self.provider in ['openrouter', 'groq']
        }


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Test connection (requires API key in environment)
    try:
        analyzer = LLMAnalyzer(provider="openrouter")
        connection_test = analyzer.test_connection()
        print(f"Connection test: {connection_test}")
        
        # Cost estimate example
        cost_estimate = analyzer.get_analysis_cost_estimate(5)
        print(f"Cost estimate for 5 profiles: {cost_estimate}")
        
    except Exception as e:
        print(f"LLM analyzer test failed: {e}")
        print("Make sure to set up API keys in .env file")