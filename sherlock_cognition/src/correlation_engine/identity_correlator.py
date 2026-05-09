import re
from typing import Dict, List, Tuple, Any, Optional
from rapidfuzz import fuzz
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from urllib.parse import urlparse


class IdentityCorrelator:
    """
    Correlation engine that analyzes profile similarities to determine 
    if profiles likely belong to the same person.
    Uses multiple scoring criteria and combines them into overall confidence.
    """
    
    def __init__(self, threshold: float = 0.6):
        self.threshold = threshold
        self.logger = logging.getLogger(__name__)
        
        # Weights for different similarity factors
        self.weights = {
            'username_similarity': 0.3,
            'bio_similarity': 0.25,
            'location_similarity': 0.2,
            'name_similarity': 0.15,
            'image_similarity': 0.1  # Placeholder for future image analysis
        }
        
        # Initialize TF-IDF vectorizer for text similarity
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            lowercase=True,
            ngram_range=(1, 2)
        )
    
    def correlate_profiles(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze profiles for identity correlation.
        
        Args:
            profiles: List of enhanced profile dictionaries
            
        Returns:
            Correlation analysis results with confidence scores and reasoning
        """
        if len(profiles) < 2:
            return {
                'confidence_score': 0.0,
                'correlation_strength': 'insufficient_data',
                'profile_pairs': [],
                'reasoning': ['Insufficient profiles for correlation analysis'],
                'potential_conflicts': [],
                'summary': 'Need at least 2 profiles for analysis'
            }
        
        # Calculate pairwise similarities
        pair_scores = self._calculate_pairwise_scores(profiles)
        
        # Analyze overall correlation
        overall_confidence = self._calculate_overall_confidence(pair_scores)
        
        # Generate reasoning and conflicts
        reasoning = self._generate_reasoning(profiles, pair_scores)
        conflicts = self._identify_conflicts(profiles, pair_scores)
        
        # Determine correlation strength
        strength = self._determine_correlation_strength(overall_confidence)
        
        return {
            'confidence_score': round(overall_confidence, 2),
            'correlation_strength': strength,
            'profile_pairs': pair_scores,
            'reasoning': reasoning,
            'potential_conflicts': conflicts,
            'summary': self._generate_summary(overall_confidence, len(profiles)),
            'detailed_analysis': self._generate_detailed_analysis(profiles, pair_scores)
        }
    
    def _calculate_pairwise_scores(self, profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Calculate similarity scores between all profile pairs."""
        pair_scores = []
        
        for i in range(len(profiles)):
            for j in range(i + 1, len(profiles)):
                profile1 = profiles[i]
                profile2 = profiles[j]
                
                scores = self._calculate_profile_similarity(profile1, profile2)
                
                pair_scores.append({
                    'profile1': {
                        'platform': profile1.get('platform'),
                        'username': profile1.get('username'),
                        'url': profile1.get('url')
                    },
                    'profile2': {
                        'platform': profile2.get('platform'),
                        'username': profile2.get('username'),
                        'url': profile2.get('url')
                    },
                    'scores': scores,
                    'overall_similarity': self._weighted_average(scores)
                })
        
        return pair_scores
    
    def _calculate_profile_similarity(self, profile1: Dict[str, Any], profile2: Dict[str, Any]) -> Dict[str, float]:
        """Calculate similarity scores between two profiles."""
        scores = {}
        
        # Username similarity
        username1 = profile1.get('username', '').lower()
        username2 = profile2.get('username', '').lower()
        scores['username_similarity'] = self._username_similarity(username1, username2)
        
        # Bio similarity
        bio1 = profile1.get('bio', '')
        bio2 = profile2.get('bio', '')
        scores['bio_similarity'] = self._text_similarity(bio1, bio2)
        
        # Location similarity
        loc1 = profile1.get('location', '')
        loc2 = profile2.get('location', '')
        scores['location_similarity'] = self._location_similarity(loc1, loc2)
        
        # Name similarity
        name1 = profile1.get('display_name', '')
        name2 = profile2.get('display_name', '')
        scores['name_similarity'] = self._name_similarity(name1, name2)
        
        # Image URL similarity (basic comparison)
        img1 = profile1.get('profile_image_url', '')
        img2 = profile2.get('profile_image_url', '')
        scores['image_similarity'] = self._image_url_similarity(img1, img2)
        
        return scores
    
    def _username_similarity(self, username1: str, username2: str) -> float:
        """Calculate username similarity with various fuzzy matching techniques."""
        if not username1 or not username2:
            return 0.0
        
        # Exact match
        if username1 == username2:
            return 1.0
        
        # Remove common prefixes/suffixes
        clean1 = re.sub(r'^(the|real|official)_?|_?(official|real|the)$', '', username1)
        clean2 = re.sub(r'^(the|real|official)_?|_?(official|real|the)$', '', username2)
        
        if clean1 == clean2:
            return 0.95
        
        # Calculate various similarity metrics
        ratio = fuzz.ratio(username1, username2) / 100.0
        partial_ratio = fuzz.partial_ratio(username1, username2) / 100.0
        token_sort_ratio = fuzz.token_sort_ratio(username1, username2) / 100.0
        
        # Check for common username patterns
        pattern_score = self._check_username_patterns(username1, username2)
        
        # Return the best score
        return max(ratio, partial_ratio, token_sort_ratio, pattern_score)
    
    def _check_username_patterns(self, username1: str, username2: str) -> float:
        """Check for common username transformation patterns."""
        # Simple replacement patterns
        replacement_patterns = [
            # Underscore/dot variations
            (r'[_\.]', ''),
        ]
        
        for pattern, replacement in replacement_patterns:
            clean1 = re.sub(pattern, replacement, username1)
            clean2 = re.sub(pattern, replacement, username2)
            if clean1 == clean2 and clean1:  # Ensure not empty
                return 0.85
        
        # Pattern matching for number/year variations
        # Check if base names match after removing numbers
        base1 = re.sub(r'\d+$', '', username1)  # Remove trailing numbers
        base2 = re.sub(r'\d+$', '', username2)
        
        if base1 == base2 and len(base1) > 2:
            return 0.8
        
        # Check if base names match after removing 4-digit years
        year_base1 = re.sub(r'\d{4}$', '', username1)  # Remove trailing 4-digit year
        year_base2 = re.sub(r'\d{4}$', '', username2)
        
        if year_base1 == year_base2 and len(year_base1) > 2:
            return 0.85
        
        # Extract base username (remove numbers and special chars)
        base1 = re.sub(r'[0-9_\-.]', '', username1)
        base2 = re.sub(r'[0-9_\-.]', '', username2)
        
        if base1 and base2 and len(base1) > 2 and len(base2) > 2:
            if base1 == base2:
                return 0.8
            elif fuzz.ratio(base1, base2) > 85:
                return 0.7
        
        return 0.0
    
    def _text_similarity(self, text1: Optional[str], text2: Optional[str]) -> float:
        """Calculate semantic similarity between text fields."""
        if not text1 or not text2:
            return 0.0
        
        # Basic fuzzy matching
        basic_similarity = fuzz.ratio(text1, text2) / 100.0
        
        try:
            # TF-IDF cosine similarity for semantic analysis
            texts = [text1.lower(), text2.lower()]
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(texts)
            
            if tfidf_matrix.shape[0] >= 2:
                cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
                # Combine both similarities
                return max(basic_similarity, cosine_sim)
            
        except Exception as e:
            self.logger.debug(f"TF-IDF similarity calculation failed: {e}")
        
        return basic_similarity
    
    def _location_similarity(self, loc1: Optional[str], loc2: Optional[str]) -> float:
        """Calculate location similarity."""
        if not loc1 or not loc2:
            return 0.0
        
        loc1_clean = loc1.lower().strip()
        loc2_clean = loc2.lower().strip()
        
        # Exact match
        if loc1_clean == loc2_clean:
            return 1.0
        
        # Extract key location components
        loc1_parts = self._extract_location_parts(loc1_clean)
        loc2_parts = self._extract_location_parts(loc2_clean)
        
        # Check for partial matches (city, state, country)
        match_score = 0.0
        for part1 in loc1_parts:
            for part2 in loc2_parts:
                similarity = fuzz.ratio(part1, part2) / 100.0
                match_score = max(match_score, similarity)
        
        # Fuzzy matching as fallback
        fuzzy_score = fuzz.partial_ratio(loc1_clean, loc2_clean) / 100.0
        
        return max(match_score, fuzzy_score)
    
    def _extract_location_parts(self, location: str) -> List[str]:
        """Extract location components (city, state, country)."""
        # Remove common separators and split
        parts = re.split(r'[,;|/\-]', location)
        cleaned_parts = []
        
        for part in parts:
            part = part.strip()
            if len(part) > 1:
                cleaned_parts.append(part)
        
        return cleaned_parts
    
    def _name_similarity(self, name1: Optional[str], name2: Optional[str]) -> float:
        """Calculate display name similarity."""
        if not name1 or not name2:
            return 0.0
        
        # Clean names (remove special characters, extra spaces)
        clean1 = re.sub(r'[^\w\s]', '', name1.lower()).strip()
        clean2 = re.sub(r'[^\w\s]', '', name2.lower()).strip()
        
        if clean1 == clean2:
            return 1.0
        
        # Split names into components
        parts1 = clean1.split()
        parts2 = clean2.split()
        
        # Check for partial name matches
        max_similarity = 0.0
        for part1 in parts1:
            for part2 in parts2:
                if len(part1) > 2 and len(part2) > 2:
                    similarity = fuzz.ratio(part1, part2) / 100.0
                    max_similarity = max(max_similarity, similarity)
        
        # Overall fuzzy matching
        overall_similarity = fuzz.ratio(clean1, clean2) / 100.0
        
        return max(max_similarity, overall_similarity)
    
    def _image_url_similarity(self, url1: Optional[str], url2: Optional[str]) -> float:
        """Basic image URL similarity (placeholder for future image analysis)."""
        if not url1 or not url2:
            return 0.0
        
        # Extract filename and compare
        try:
            path1 = urlparse(url1).path
            path2 = urlparse(url2).path
            
            filename1 = path1.split('/')[-1] if path1 else ''
            filename2 = path2.split('/')[-1] if path2 else ''
            
            if filename1 and filename2:
                return fuzz.ratio(filename1, filename2) / 100.0
        
        except Exception:
            pass
        
        return 0.0
    
    def _weighted_average(self, scores: Dict[str, float]) -> float:
        """Calculate weighted average of similarity scores."""
        total_weight = 0.0
        weighted_sum = 0.0
        
        for metric, score in scores.items():
            if metric in self.weights:
                weight = self.weights[metric]
                weighted_sum += score * weight
                total_weight += weight
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0
    
    def _calculate_overall_confidence(self, pair_scores: List[Dict[str, Any]]) -> float:
        """Calculate overall confidence from pairwise scores."""
        if not pair_scores:
            return 0.0
        
        # Use average of all pairwise similarities
        similarities = [pair['overall_similarity'] for pair in pair_scores]
        return sum(similarities) / len(similarities)
    
    def _generate_reasoning(self, profiles: List[Dict[str, Any]], 
                          pair_scores: List[Dict[str, Any]]) -> List[str]:
        """Generate human-readable reasoning for the correlation."""
        reasoning = []
        
        # Analyze common patterns
        platforms = [p.get('platform') for p in profiles]
        usernames = [p.get('username') for p in profiles]
        bios = [p.get('bio') for p in profiles if p.get('bio')]
        locations = [p.get('location') for p in profiles if p.get('location')]
        
        # Platform diversity
        unique_platforms = set(platforms)
        if len(unique_platforms) > 1:
            reasoning.append(f"Found profiles across {len(unique_platforms)} different platforms: {', '.join(unique_platforms)}")
        
        # Username patterns
        if len(set(usernames)) > 1:
            similarities = []
            for pair in pair_scores:
                username_sim = pair['scores']['username_similarity']
                if username_sim > 0.7:
                    similarities.append(f"Similar usernames: {pair['profile1']['username']} ↔ {pair['profile2']['username']}")
            
            reasoning.extend(similarities[:3])  # Limit to top 3
        
        # Bio similarities
        if len(bios) >= 2:
            bio_keywords = self._extract_common_keywords(bios)
            if bio_keywords:
                reasoning.append(f"Common bio keywords: {', '.join(bio_keywords[:5])}")
        
        # Location matches
        if len(locations) >= 2:
            location_matches = self._find_location_matches(locations)
            if location_matches:
                reasoning.append(f"Location matches: {', '.join(location_matches)}")
        
        # High similarity pairs
        high_sim_pairs = [pair for pair in pair_scores if pair['overall_similarity'] > 0.8]
        if high_sim_pairs:
            reasoning.append(f"Found {len(high_sim_pairs)} highly similar profile pairs")
        
        return reasoning[:5]  # Limit to top 5 reasons
    
    def _identify_conflicts(self, profiles: List[Dict[str, Any]], 
                           pair_scores: List[Dict[str, Any]]) -> List[str]:
        """Identify potential conflicts or contradictions."""
        conflicts = []
        
        # Check for contradictory locations
        locations = [p.get('location') for p in profiles if p.get('location')]
        if len(set(locations)) > 1:
            unique_locations = set(locations)
            if len(unique_locations) > 2:  # More than 2 different locations might be suspicious
                conflicts.append(f"Multiple different locations mentioned: {', '.join(unique_locations)}")
        
        # Check for very different usernames
        low_username_pairs = [pair for pair in pair_scores 
                             if pair['scores']['username_similarity'] < 0.3]
        if len(low_username_pairs) > len(pair_scores) * 0.7:  # Most pairs have low username similarity
            conflicts.append("Most usernames are very different from each other")
        
        # Check for missing profile information
        profiles_without_bio = [p for p in profiles if not p.get('bio')]
        if len(profiles_without_bio) > len(profiles) * 0.5:
            conflicts.append("Many profiles lack biographical information")
        
        # Check for extraction errors
        profiles_with_errors = [p for p in profiles if p.get('extraction_error')]
        if profiles_with_errors:
            conflicts.append(f"{len(profiles_with_errors)} profiles had data extraction issues")
        
        return conflicts[:3]  # Limit to top 3 conflicts
    
    def _extract_common_keywords(self, texts: List[str]) -> List[str]:
        """Extract common keywords from text fields."""
        if not texts:
            return []
        
        # Simple keyword extraction
        all_words = []
        for text in texts:
            words = re.findall(r'\w+', text.lower())
            all_words.extend([w for w in words if len(w) > 3])
        
        # Count word frequency
        word_count = {}
        for word in all_words:
            word_count[word] = word_count.get(word, 0) + 1
        
        # Return words that appear in multiple texts
        common_words = [word for word, count in word_count.items() if count >= 2]
        return sorted(common_words, key=lambda w: word_count[w], reverse=True)[:10]
    
    def _find_location_matches(self, locations: List[str]) -> List[str]:
        """Find matching location components."""
        matches = []
        for i, loc1 in enumerate(locations):
            for j, loc2 in enumerate(locations[i+1:], i+1):
                if self._location_similarity(loc1, loc2) > 0.7:
                    matches.append(f"{loc1} ↔ {loc2}")
        
        return matches
    
    def _determine_correlation_strength(self, confidence: float) -> str:
        """Determine correlation strength based on confidence score."""
        if confidence >= 0.8:
            return 'very_strong'
        elif confidence >= 0.7:
            return 'strong'
        elif confidence >= 0.6:
            return 'moderate'
        elif confidence >= 0.4:
            return 'weak'
        else:
            return 'very_weak'
    
    def _generate_summary(self, confidence: float, num_profiles: int) -> str:
        """Generate a summary of the correlation analysis."""
        strength = self._determine_correlation_strength(confidence)
        
        strength_descriptions = {
            'very_strong': 'Very likely the same person',
            'strong': 'Likely the same person',
            'moderate': 'Possibly the same person',
            'weak': 'Unlikely to be the same person',
            'very_weak': 'Very unlikely to be the same person'
        }
        
        description = strength_descriptions.get(strength, 'Unknown correlation')
        
        return f"Analyzed {num_profiles} profiles with {confidence:.0%} confidence. {description}."
    
    def _generate_detailed_analysis(self, profiles: List[Dict[str, Any]], 
                                   pair_scores: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate detailed analysis for advanced users."""
        return {
            'total_profiles': len(profiles),
            'platforms_covered': list(set(p.get('platform') for p in profiles)),
            'avg_similarity_score': np.mean([pair['overall_similarity'] for pair in pair_scores]),
            'similarity_distribution': {
                'high': len([p for p in pair_scores if p['overall_similarity'] >= 0.8]),
                'medium': len([p for p in pair_scores if 0.6 <= p['overall_similarity'] < 0.8]),
                'low': len([p for p in pair_scores if p['overall_similarity'] < 0.6])
            },
            'data_completeness': {
                'with_bio': len([p for p in profiles if p.get('bio')]),
                'with_location': len([p for p in profiles if p.get('location')]),
                'with_image': len([p for p in profiles if p.get('profile_image_url')]),
                'extraction_errors': len([p for p in profiles if p.get('extraction_error')])
            }
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    correlator = IdentityCorrelator()
    
    # Example profiles
    sample_profiles = [
        {
            'platform': 'GitHub',
            'username': 'john_doe',
            'bio': 'Software engineer interested in cybersecurity',
            'location': 'San Francisco, CA',
            'display_name': 'John Doe'
        },
        {
            'platform': 'Twitter',
            'username': 'johndoe123',
            'bio': 'Cybersecurity enthusiast and developer',
            'location': 'San Francisco',
            'display_name': 'John D.'
        }
    ]
    
    result = correlator.correlate_profiles(sample_profiles)
    print(f"Confidence: {result['confidence_score']}")
    print(f"Reasoning: {result['reasoning']}")
    print(f"Summary: {result['summary']}")