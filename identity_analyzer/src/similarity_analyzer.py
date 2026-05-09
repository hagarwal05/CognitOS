from typing import Dict, List, Any
import requests
from bs4 import BeautifulSoup
from rapidfuzz import fuzz
import re
import logging
from urllib.parse import urlparse
import time


class SimilarityAnalyzer:
    """Streamlined similarity analysis for profiles."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
    
    def analyze_profiles(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze profile similarity and determine if they belong to same person.
        
        Returns:
            Analysis results with confidence score and reasoning
        """
        if len(profiles) < 2:
            return {
                'confidence': 0.0,
                'likely_same_person': False,
                'reasoning': ["Need at least 2 profiles for analysis"],
                'profile_count': len(profiles),
                'enhanced_profiles': profiles
            }
        
        # Enhance profiles with scraped data
        enhanced_profiles = self._enhance_profiles(profiles[:10])  # Limit for performance
        
        # Calculate similarity scores
        similarities = self._calculate_similarities(enhanced_profiles)
        
        # Generate analysis
        confidence = self._calculate_confidence(similarities)
        reasoning = self._generate_reasoning(enhanced_profiles, similarities)
        
        return {
            'confidence': round(confidence, 2),
            'likely_same_person': confidence > 0.6,
            'reasoning': reasoning,
            'profile_count': len(enhanced_profiles),
            'enhanced_profiles': enhanced_profiles,
            'similarities': similarities
        }
    
    def _enhance_profiles(self, profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Enhance profiles by scraping additional data."""
        enhanced = []
        
        for profile in profiles:
            enhanced_profile = profile.copy()
            
            try:
                # Extract additional info from URL
                bio, name, location = self._scrape_profile(profile['url'])
                
                enhanced_profile.update({
                    'bio': bio,
                    'display_name': name,
                    'location': location,
                    'enhanced': True
                })
                
                # Rate limiting
                time.sleep(0.5)
                
            except Exception as e:
                self.logger.debug(f"Failed to enhance {profile['url']}: {e}")
                enhanced_profile['enhanced'] = False
            
            enhanced.append(enhanced_profile)
        
        return enhanced
    
    def _scrape_profile(self, url: str) -> tuple:
        """Scrape profile data from URL."""
        try:
            response = self.session.get(url, timeout=5)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract bio/description
            bio = None
            for selector in ['meta[name="description"]', '.bio', '.description', '.about']:
                element = soup.select_one(selector)
                if element:
                    bio = element.get('content') if element.name == 'meta' else element.get_text(strip=True)
                    if bio and len(bio) > 10:
                        break
            
            # Extract name
            name = None
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text(strip=True)
                # Clean up title to extract name
                name = re.sub(r'\s*[|\-@]\s*.+$', '', title).strip()
            
            # Extract location (basic)
            location = None
            location_selectors = ['.location', '[data-location]', '.geo']
            for selector in location_selectors:
                element = soup.select_one(selector)
                if element:
                    location = element.get_text(strip=True)
                    break
            
            return bio, name, location
            
        except Exception as e:
            self.logger.debug(f"Scraping failed for {url}: {e}")
            return None, None, None
    
    def _calculate_similarities(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate various similarity metrics."""
        if len(profiles) < 2:
            return {}
        
        # Username similarities
        usernames = [p['username'] for p in profiles]
        username_sim = self._username_similarity(usernames)
        
        # Bio similarities
        bios = [p.get('bio', '') for p in profiles if p.get('bio')]
        bio_sim = self._text_similarity(bios) if len(bios) > 1 else 0.0
        
        # Name similarities
        names = [p.get('display_name', '') for p in profiles if p.get('display_name')]
        name_sim = self._text_similarity(names) if len(names) > 1 else 0.0
        
        # Location similarities
        locations = [p.get('location', '') for p in profiles if p.get('location')]
        location_sim = self._text_similarity(locations) if len(locations) > 1 else 0.0
        
        # Platform diversity (lower is more suspicious)
        platform_diversity = len(set(p['platform'] for p in profiles)) / len(profiles)
        
        return {
            'username_similarity': username_sim,
            'bio_similarity': bio_sim,
            'name_similarity': name_sim,
            'location_similarity': location_sim,
            'platform_diversity': platform_diversity,
            'data_richness': sum(1 for p in profiles if p.get('enhanced', False)) / len(profiles)
        }
    
    def _username_similarity(self, usernames: List[str]) -> float:
        """Calculate average similarity between usernames."""
        if len(usernames) < 2:
            return 0.0
        
        similarities = []
        for i in range(len(usernames)):
            for j in range(i + 1, len(usernames)):
                sim = fuzz.ratio(usernames[i].lower(), usernames[j].lower()) / 100.0
                similarities.append(sim)
        
        return sum(similarities) / len(similarities) if similarities else 0.0
    
    def _text_similarity(self, texts: List[str]) -> float:
        """Calculate average similarity between text fields."""
        if len(texts) < 2:
            return 0.0
        
        # Filter out empty texts
        texts = [t.strip() for t in texts if t and t.strip()]
        if len(texts) < 2:
            return 0.0
        
        similarities = []
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                sim = fuzz.partial_ratio(texts[i].lower(), texts[j].lower()) / 100.0
                similarities.append(sim)
        
        return sum(similarities) / len(similarities) if similarities else 0.0
    
    def _calculate_confidence(self, similarities: Dict[str, Any]) -> float:
        """Calculate overall confidence score."""
        if not similarities:
            return 0.0
        
        # Weighted scoring
        weights = {
            'username_similarity': 0.4,
            'bio_similarity': 0.3,
            'name_similarity': 0.2,
            'location_similarity': 0.1
        }
        
        weighted_score = 0.0
        total_weight = 0.0
        
        for metric, weight in weights.items():
            if metric in similarities:
                weighted_score += similarities[metric] * weight
                total_weight += weight
        
        base_confidence = weighted_score / total_weight if total_weight > 0 else 0.0
        
        # Adjust based on data richness
        data_bonus = similarities.get('data_richness', 0) * 0.1
        
        # Adjust based on platform diversity (too many different platforms is suspicious)
        diversity_penalty = max(0, (similarities.get('platform_diversity', 1) - 0.3) * 0.2)
        
        final_confidence = base_confidence + data_bonus - diversity_penalty
        
        return max(0.0, min(1.0, final_confidence))
    
    def _generate_reasoning(self, profiles: List[Dict[str, Any]], 
                          similarities: Dict[str, Any]) -> List[str]:
        """Generate human-readable reasoning."""
        reasoning = []
        
        # Profile count
        reasoning.append(f"Analyzed {len(profiles)} profiles across different platforms")
        
        # Username analysis
        if similarities.get('username_similarity', 0) > 0.7:
            reasoning.append("High username similarity detected")
        elif similarities.get('username_similarity', 0) > 0.4:
            reasoning.append("Moderate username similarity found")
        else:
            reasoning.append("Low username similarity")
        
        # Bio analysis
        bios_available = sum(1 for p in profiles if p.get('bio'))
        if bios_available > 1:
            if similarities.get('bio_similarity', 0) > 0.6:
                reasoning.append("Similar biographical information found")
            else:
                reasoning.append("Different biographical content")
        
        # Name analysis
        names_available = sum(1 for p in profiles if p.get('display_name'))
        if names_available > 1:
            if similarities.get('name_similarity', 0) > 0.7:
                reasoning.append("Consistent name usage across platforms")
            else:
                reasoning.append("Different names used on platforms")
        
        # Location analysis
        locations_available = sum(1 for p in profiles if p.get('location'))
        if locations_available > 1:
            if similarities.get('location_similarity', 0) > 0.8:
                reasoning.append("Consistent location information")
            else:
                reasoning.append("Different location data")
        
        # Data quality
        enhanced_count = sum(1 for p in profiles if p.get('enhanced', False))
        reasoning.append(f"Successfully enhanced {enhanced_count}/{len(profiles)} profiles")
        
        return reasoning[:6]  # Limit to most relevant points


if __name__ == "__main__":
    # Test the analyzer
    logging.basicConfig(level=logging.INFO)
    
    sample_profiles = [
        {
            'platform': 'GitHub',
            'username': 'johndoe',
            'url': 'https://github.com/johndoe'
        },
        {
            'platform': 'Twitter',
            'username': 'john_doe',
            'url': 'https://twitter.com/john_doe'
        }
    ]
    
    analyzer = SimilarityAnalyzer()
    results = analyzer.analyze_profiles(sample_profiles)
    print(f"Analysis results: {results}")