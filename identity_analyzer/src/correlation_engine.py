from typing import Dict, List, Any
import logging
from rapidfuzz import fuzz
import re
from collections import Counter
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class ProfileExtractor:
    """Extract and enhance profile information."""
    
    def __init__(self, timeout: int = 5, delay: float = 0.5):
        self.timeout = timeout
        self.delay = delay
        self.logger = logging.getLogger(__name__)
    
    def extract_profile_details(self, profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract additional details from profiles (placeholder)."""
        # For now, return profiles as-is since web scraping would require more setup
        return profiles
    
    def clean_and_normalize_profiles(self, profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Clean and normalize profile data."""
        cleaned = []
        
        for profile in profiles:
            cleaned_profile = {
                'platform': profile.get('platform', '').strip(),
                'username': profile.get('username', '').strip().lower(),
                'url': profile.get('url', ''),
                'bio': profile.get('bio', ''),
                'location': profile.get('location', ''),
                'display_name': profile.get('display_name', ''),
                'enhanced': profile.get('enhanced', False)
            }
            
            # Clean bio text
            if cleaned_profile['bio']:
                cleaned_profile['bio'] = re.sub(r'\s+', ' ', cleaned_profile['bio']).strip()
            
            # Normalize location
            if cleaned_profile['location']:
                cleaned_profile['location'] = cleaned_profile['location'].strip().title()
            
            cleaned.append(cleaned_profile)
        
        return cleaned


class IdentityCorrelator:
    """Advanced identity correlation engine."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.weights = {
            'username_similarity': 0.4,
            'bio_similarity': 0.3,
            'location_similarity': 0.2,
            'name_similarity': 0.1
        }
    
    def correlate_profiles(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Correlate profiles to determine if they belong to same person."""
        
        if len(profiles) < 2:
            return {
                'confidence_score': 0.0,
                'correlation_strength': 'insufficient_data',
                'reasoning': ['Need at least 2 profiles for correlation analysis'],
                'potential_conflicts': [],
                'profile_analysis': {}
            }
        
        # Calculate individual similarities
        similarities = self._calculate_similarities(profiles)
        
        # Calculate weighted confidence score
        confidence = self._calculate_weighted_confidence(similarities)
        
        # Determine correlation strength
        strength = self._determine_correlation_strength(confidence)
        
        # Generate reasoning and conflicts
        reasoning = self._generate_reasoning(profiles, similarities)
        conflicts = self._identify_conflicts(profiles, similarities)
        
        # Profile analysis
        analysis = self._analyze_profile_patterns(profiles)
        
        return {
            'confidence_score': round(confidence, 3),
            'correlation_strength': strength,
            'reasoning': reasoning,
            'potential_conflicts': conflicts,
            'profile_analysis': analysis,
            'similarity_breakdown': similarities
        }
    
    def _calculate_similarities(self, profiles: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate various similarity metrics."""
        
        # Username similarity
        usernames = [p['username'] for p in profiles if p['username']]
        username_sim = self._username_similarity(usernames) if len(usernames) > 1 else 0.0
        
        # Bio similarity
        bios = [p.get('bio', '') for p in profiles if p.get('bio')]
        bio_sim = self._text_similarity(bios) if len(bios) > 1 else 0.0
        
        # Location similarity
        locations = [p.get('location', '') for p in profiles if p.get('location')]
        location_sim = self._location_similarity(locations) if len(locations) > 1 else 0.0
        
        # Name similarity
        names = [p.get('display_name', '') for p in profiles if p.get('display_name')]
        name_sim = self._name_similarity(names) if len(names) > 1 else 0.0
        
        return {
            'username_similarity': username_sim,
            'bio_similarity': bio_sim,
            'location_similarity': location_sim,
            'name_similarity': name_sim
        }
    
    def _username_similarity(self, usernames: List[str]) -> float:
        """Calculate username similarity using multiple methods."""
        if len(usernames) < 2:
            return 0.0
        
        similarities = []
        
        for i in range(len(usernames)):
            for j in range(i + 1, len(usernames)):
                user1, user2 = usernames[i], usernames[j]
                
                # Direct similarity
                direct_sim = fuzz.ratio(user1, user2) / 100.0
                
                # Pattern-based similarity
                pattern_sim = self._pattern_similarity(user1, user2)
                
                # Combined score
                combined = (direct_sim * 0.7) + (pattern_sim * 0.3)
                similarities.append(combined)
        
        return sum(similarities) / len(similarities) if similarities else 0.0
    
    def _pattern_similarity(self, user1: str, user2: str) -> float:
        """Analyze username patterns for similarity."""
        # Extract base patterns (remove numbers, special chars)
        base1 = re.sub(r'[0-9_.-]', '', user1)
        base2 = re.sub(r'[0-9_.-]', '', user2)
        
        if not base1 or not base2:
            return 0.0
        
        # Check if one is substring of other
        if base1 in base2 or base2 in base1:
            return 0.8
        
        # Fuzzy match on base patterns
        return fuzz.ratio(base1, base2) / 100.0
    
    def _text_similarity(self, texts: List[str]) -> float:
        """Calculate semantic similarity between text fields."""
        if len(texts) < 2:
            return 0.0
        
        # Filter empty texts
        texts = [t.strip() for t in texts if t and t.strip()]
        if len(texts) < 2:
            return 0.0
        
        try:
            # Use TF-IDF for semantic similarity
            vectorizer = TfidfVectorizer(stop_words='english', lowercase=True)
            tfidf_matrix = vectorizer.fit_transform(texts)
            
            # Calculate pairwise cosine similarities
            similarities = []
            for i in range(len(texts)):
                for j in range(i + 1, len(texts)):
                    sim = cosine_similarity(tfidf_matrix[i:i+1], tfidf_matrix[j:j+1])[0][0]
                    similarities.append(sim)
            
            return sum(similarities) / len(similarities) if similarities else 0.0
            
        except Exception:
            # Fallback to fuzzy string matching
            similarities = []
            for i in range(len(texts)):
                for j in range(i + 1, len(texts)):
                    sim = fuzz.partial_ratio(texts[i], texts[j]) / 100.0
                    similarities.append(sim)
            
            return sum(similarities) / len(similarities) if similarities else 0.0
    
    def _location_similarity(self, locations: List[str]) -> float:
        """Calculate location similarity."""
        if len(locations) < 2:
            return 0.0
        
        similarities = []
        
        for i in range(len(locations)):
            for j in range(i + 1, len(locations)):
                loc1, loc2 = locations[i].lower(), locations[j].lower()
                
                # Direct match
                if loc1 == loc2:
                    similarities.append(1.0)
                    continue
                
                # Partial match (one contains the other)
                if loc1 in loc2 or loc2 in loc1:
                    similarities.append(0.8)
                    continue
                
                # Fuzzy match
                sim = fuzz.ratio(loc1, loc2) / 100.0
                similarities.append(sim)
        
        return sum(similarities) / len(similarities) if similarities else 0.0
    
    def _name_similarity(self, names: List[str]) -> float:
        """Calculate display name similarity."""
        if len(names) < 2:
            return 0.0
        
        similarities = []
        
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                name1, name2 = names[i].lower().strip(), names[j].lower().strip()
                
                # Extract first/last names
                parts1 = name1.split()
                parts2 = name2.split()
                
                # Check for common parts
                common_parts = set(parts1) & set(parts2)
                
                if common_parts:
                    # High similarity if names share parts
                    similarities.append(0.9)
                else:
                    # Fuzzy match
                    sim = fuzz.ratio(name1, name2) / 100.0
                    similarities.append(sim)
        
        return sum(similarities) / len(similarities) if similarities else 0.0
    
    def _calculate_weighted_confidence(self, similarities: Dict[str, float]) -> float:
        """Calculate weighted confidence score."""
        total_weight = 0
        weighted_sum = 0
        
        for metric, score in similarities.items():
            if metric in self.weights and score > 0:
                weight = self.weights[metric]
                weighted_sum += score * weight
                total_weight += weight
        
        if total_weight == 0:
            return 0.0
        
        base_confidence = weighted_sum / total_weight
        
        # Apply bonuses/penalties
        # Bonus for multiple data points
        data_points = sum(1 for score in similarities.values() if score > 0)
        data_bonus = min(0.1, data_points * 0.025)
        
        return min(1.0, base_confidence + data_bonus)
    
    def _determine_correlation_strength(self, confidence: float) -> str:
        """Determine correlation strength category."""
        if confidence >= 0.8:
            return 'very_strong'
        elif confidence >= 0.6:
            return 'strong'
        elif confidence >= 0.4:
            return 'moderate'
        elif confidence >= 0.2:
            return 'weak'
        else:
            return 'very_weak'
    
    def _generate_reasoning(self, profiles: List[Dict[str, Any]], 
                          similarities: Dict[str, float]) -> List[str]:
        """Generate human-readable reasoning for the correlation."""
        reasoning = []
        
        # Profile count
        reasoning.append(f"Analyzed {len(profiles)} profiles across different platforms")
        
        # Username analysis
        username_sim = similarities.get('username_similarity', 0)
        if username_sim > 0.7:
            reasoning.append("Strong username similarity patterns detected")
        elif username_sim > 0.4:
            reasoning.append("Moderate username similarity found")
        elif username_sim > 0:
            reasoning.append("Some username similarity detected")
        
        # Bio analysis
        bio_sim = similarities.get('bio_similarity', 0)
        if bio_sim > 0.6:
            reasoning.append("Similar biographical content and interests")
        elif bio_sim > 0.3:
            reasoning.append("Some overlap in biographical information")
        
        # Location analysis
        location_sim = similarities.get('location_similarity', 0)
        if location_sim > 0.8:
            reasoning.append("Consistent location information across profiles")
        elif location_sim > 0.5:
            reasoning.append("Similar geographic regions mentioned")
        
        # Name analysis
        name_sim = similarities.get('name_similarity', 0)
        if name_sim > 0.7:
            reasoning.append("Consistent display names across platforms")
        
        # Platform diversity
        platforms = set(p['platform'] for p in profiles)
        if len(platforms) > 5:
            reasoning.append(f"Presence across {len(platforms)} different platforms")
        
        return reasoning[:6]  # Limit to most important points
    
    def _identify_conflicts(self, profiles: List[Dict[str, Any]], 
                           similarities: Dict[str, float]) -> List[str]:
        """Identify potential conflicts in the correlation."""
        conflicts = []
        
        # Check for very different usernames
        if similarities.get('username_similarity', 0) < 0.2 and len(profiles) > 2:
            conflicts.append("Significantly different usernames detected")
        
        # Check for conflicting locations
        locations = [p['location'] for p in profiles if p['location']]
        if len(locations) > 1 and similarities.get('location_similarity', 0) < 0.3:
            conflicts.append("Different geographic locations mentioned")
        
        # Check for conflicting bios
        bios = [p['bio'] for p in profiles if p['bio']]
        if len(bios) > 1 and similarities.get('bio_similarity', 0) < 0.2:
            conflicts.append("Very different biographical content")
        
        # Check for platform clustering (could indicate different people)
        platform_groups = {}
        for profile in profiles:
            platform = profile['platform'].lower()
            if any(tech in platform for tech in ['github', 'stackoverflow', 'gitlab']):
                platform_groups.setdefault('tech', []).append(profile)
            elif any(social in platform for social in ['twitter', 'instagram', 'facebook']):
                platform_groups.setdefault('social', []).append(profile)
            else:
                platform_groups.setdefault('other', []).append(profile)
        
        if len(platform_groups) == 1 and len(profiles) > 3:
            conflicts.append("Profiles clustered in single platform category")
        
        return conflicts[:4]  # Limit to most significant conflicts
    
    def _analyze_profile_patterns(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze patterns across profiles."""
        
        # Platform distribution
        platforms = [p['platform'] for p in profiles]
        platform_counts = Counter(platforms)
        
        # Data availability
        has_bio = sum(1 for p in profiles if p.get('bio'))
        has_location = sum(1 for p in profiles if p.get('location'))
        has_name = sum(1 for p in profiles if p.get('display_name'))
        
        # Username patterns
        usernames = [p['username'] for p in profiles if p['username']]
        avg_username_length = sum(len(u) for u in usernames) / len(usernames) if usernames else 0
        
        return {
            'total_profiles': len(profiles),
            'platform_distribution': dict(platform_counts.most_common()),
            'data_completeness': {
                'bio_coverage': has_bio / len(profiles),
                'location_coverage': has_location / len(profiles),
                'name_coverage': has_name / len(profiles)
            },
            'username_stats': {
                'average_length': round(avg_username_length, 1),
                'unique_patterns': len(set(re.sub(r'[0-9_.-]', '', u) for u in usernames))
            }
        }