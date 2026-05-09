from typing import Dict, List, Any
import logging
from rapidfuzz import fuzz
import re
from collections import Counter
import numpy as np
from datetime import datetime
import json


class EnhancedIdentityCorrelator:
    """
    Advanced identity correlation engine that analyzes rich metadata from Maigret.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Weighted scoring system for different factors
        self.weights = {
            'username_similarity': 0.25,
            'metadata_consistency': 0.20,
            'temporal_patterns': 0.15,
            'bio_similarity': 0.15,
            'image_similarity': 0.10,
            'social_patterns': 0.10,
            'location_similarity': 0.05
        }
    
    def correlate_profiles(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Perform comprehensive identity correlation analysis.
        
        Args:
            profiles: List of profile dictionaries with metadata
            
        Returns:
            Detailed correlation analysis results
        """
        if len(profiles) < 2:
            return {
                'confidence_score': 0.0,
                'correlation_strength': 'insufficient_data',
                'likely_same_person': False,
                'reasoning': ['Need at least 2 profiles for correlation analysis'],
                'metadata_analysis': {},
                'recommendations': ['Insufficient data for analysis']
            }
        
        self.logger.info(f"Analyzing {len(profiles)} profiles for identity correlation")
        
        # Perform multi-dimensional analysis
        analysis_results = {
            'username_similarity': self._analyze_username_patterns(profiles),
            'metadata_consistency': self._analyze_metadata_consistency(profiles),
            'temporal_patterns': self._analyze_temporal_patterns(profiles),
            'bio_similarity': self._analyze_bio_similarity(profiles),
            'image_similarity': self._analyze_image_similarity(profiles),
            'social_patterns': self._analyze_social_patterns(profiles),
            'location_similarity': self._analyze_location_similarity(profiles)
        }
        
        # Calculate weighted confidence score
        confidence = self._calculate_weighted_confidence(analysis_results)
        
        # Determine correlation strength
        strength = self._determine_strength(confidence)
        
        # Generate detailed reasoning
        reasoning = self._generate_detailed_reasoning(profiles, analysis_results)
        
        # Generate actionable recommendations
        recommendations = self._generate_recommendations(profiles, analysis_results, confidence)
        
        # Detect potential conflicts
        conflicts = self._identify_conflicts(profiles, analysis_results)
        
        return {
            'confidence_score': round(confidence, 3),
            'correlation_strength': strength,
            'likely_same_person': confidence >= 0.6,
            'reasoning': reasoning,
            'analysis_breakdown': analysis_results,
            'metadata_analysis': self._summarize_metadata(profiles),
            'potential_conflicts': conflicts,
            'recommendations': recommendations,
            'profile_summary': {
                'total_profiles': len(profiles),
                'platforms': [p['platform'] for p in profiles],
                'total_metadata_points': sum(len(p.get('metadata', {})) for p in profiles),
                'data_richness': self._calculate_data_richness(profiles)
            }
        }
    
    def _analyze_username_patterns(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze username similarity and patterns."""
        usernames = [p.get('username', '') for p in profiles if p.get('username')]
        
        if len(usernames) < 2:
            return {'score': 0.0, 'patterns': [], 'variations': []}
        
        similarities = []
        patterns = []
        
        # Calculate pairwise similarities
        for i in range(len(usernames)):
            for j in range(i + 1, len(usernames)):
                user1, user2 = usernames[i].lower(), usernames[j].lower()
                
                # Direct similarity
                direct_sim = fuzz.ratio(user1, user2) / 100.0
                
                # Pattern-based similarity (remove numbers, special chars)
                clean1 = re.sub(r'[0-9_.-]', '', user1)
                clean2 = re.sub(r'[0-9_.-]', '', user2)
                pattern_sim = fuzz.ratio(clean1, clean2) / 100.0 if clean1 and clean2 else 0.0
                
                # Check for common transformations
                transformation_sim = self._check_username_transformations(user1, user2)
                
                # Combined score
                combined = max(direct_sim, pattern_sim, transformation_sim)
                similarities.append(combined)
                
                if combined > 0.7:
                    patterns.append(f"High similarity: {user1} ↔ {user2} ({combined:.1%})")
        
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0.0
        
        return {
            'score': avg_similarity,
            'patterns': patterns,
            'variations': list(set(usernames)),
            'transformation_detected': any(s > 0.8 for s in similarities)
        }
    
    def _check_username_transformations(self, user1: str, user2: str) -> float:
        """Check for common username transformation patterns."""
        # Common transformations
        transformations = [
            (r'[._-]', ''),  # Remove separators
            (r'\d+$', ''),   # Remove trailing numbers
            (r'^\d+', ''),   # Remove leading numbers
        ]
        
        for pattern, replacement in transformations:
            t1 = re.sub(pattern, replacement, user1)
            t2 = re.sub(pattern, replacement, user2)
            
            if t1 and t2 and t1 == t2:
                return 0.9  # High confidence for transformation match
        
        # Check for one being substring of other
        if user1 in user2 or user2 in user1:
            return 0.8
        
        return 0.0
    
    def _analyze_metadata_consistency(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze consistency across profile metadata."""
        metadata_scores = []
        consistency_factors = []
        
        # Extract all metadata fields
        all_metadata = {}
        for profile in profiles:
            metadata = profile.get('metadata', {})
            for key, value in metadata.items():
                if value and str(value).strip():  # Only non-empty values
                    if key not in all_metadata:
                        all_metadata[key] = []
                    all_metadata[key].append(str(value).strip())
        
        # Analyze consistency of each field
        for field, values in all_metadata.items():
            if len(values) >= 2:
                unique_values = list(set(values))
                consistency_ratio = 1.0 - (len(unique_values) - 1) / len(values)
                metadata_scores.append(consistency_ratio)
                
                if consistency_ratio > 0.8:
                    consistency_factors.append(f"Consistent {field}: {unique_values[0]}")
                elif consistency_ratio < 0.5:
                    consistency_factors.append(f"Conflicting {field}: {unique_values}")
        
        avg_consistency = sum(metadata_scores) / len(metadata_scores) if metadata_scores else 0.5
        
        return {
            'score': avg_consistency,
            'consistent_fields': [f for f in consistency_factors if 'Consistent' in f],
            'conflicting_fields': [f for f in consistency_factors if 'Conflicting' in f],
            'total_metadata_fields': len(all_metadata)
        }
    
    def _analyze_temporal_patterns(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze temporal patterns in account creation dates."""
        creation_dates = []
        
        for profile in profiles:
            metadata = profile.get('metadata', {})
            created_at = metadata.get('created_at')
            
            if created_at:
                try:
                    # Parse various date formats
                    if 'T' in created_at:
                        date = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    else:
                        date = datetime.strptime(created_at, '%Y-%m-%d')
                    creation_dates.append(date)
                except:
                    continue
        
        if len(creation_dates) < 2:
            return {'score': 0.5, 'patterns': [], 'date_range_days': 0}
        
        # Sort dates
        creation_dates.sort()
        
        # Calculate date ranges
        date_range = (creation_dates[-1] - creation_dates[0]).days
        
        # Score based on temporal clustering
        if date_range <= 30:  # Within a month
            temporal_score = 0.9
            pattern = "Accounts created within 30 days"
        elif date_range <= 365:  # Within a year
            temporal_score = 0.7
            pattern = "Accounts created within same year"
        elif date_range <= 365 * 3:  # Within 3 years
            temporal_score = 0.5
            pattern = "Accounts created within 3 years"
        else:
            temporal_score = 0.3
            pattern = f"Accounts span {date_range // 365} years"
        
        return {
            'score': temporal_score,
            'patterns': [pattern],
            'date_range_days': date_range,
            'creation_dates': [d.strftime('%Y-%m-%d') for d in creation_dates]
        }
    
    def _analyze_bio_similarity(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze similarity in biographical information."""
        bios = []
        
        for profile in profiles:
            metadata = profile.get('metadata', {})
            bio = metadata.get('bio') or metadata.get('display_name', '')
            if bio and len(bio.strip()) > 3:
                bios.append(bio.strip().lower())
        
        if len(bios) < 2:
            return {'score': 0.0, 'common_themes': [], 'bio_lengths': []}
        
        # Calculate semantic similarity
        similarities = []
        for i in range(len(bios)):
            for j in range(i + 1, len(bios)):
                sim = fuzz.partial_ratio(bios[i], bios[j]) / 100.0
                similarities.append(sim)
        
        # Find common themes/keywords
        all_words = []
        for bio in bios:
            words = re.findall(r'\b\w+\b', bio.lower())
            all_words.extend([w for w in words if len(w) > 3])
        
        common_words = [word for word, count in Counter(all_words).most_common(5) if count >= 2]
        
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0.0
        
        return {
            'score': avg_similarity,
            'common_themes': common_words,
            'bio_lengths': [len(bio) for bio in bios],
            'semantic_overlap': avg_similarity
        }
    
    def _analyze_image_similarity(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze profile image patterns and similarity."""
        image_urls = []
        gravatar_hashes = []
        
        for profile in profiles:
            metadata = profile.get('metadata', {})
            
            # Collect image URLs
            image = metadata.get('profile_image')
            if image:
                image_urls.append(image)
            
            # Collect Gravatar information
            email_hash = metadata.get('email_hash')
            if email_hash:
                gravatar_hashes.append(email_hash)
        
        score = 0.0
        patterns = []
        
        # Check for identical Gravatar hashes (strong indicator)
        if len(set(gravatar_hashes)) == 1 and len(gravatar_hashes) >= 2:
            score = 0.95
            patterns.append(f"Identical Gravatar hash across {len(gravatar_hashes)} profiles")
        
        # Check for similar image URLs (domain patterns)
        elif len(image_urls) >= 2:
            domains = [re.search(r'://([^/]+)', url).group(1) if '://' in url else '' for url in image_urls]
            if len(set(domains)) == 1:
                score = 0.6
                patterns.append("Same image hosting service")
        
        return {
            'score': score,
            'patterns': patterns,
            'image_count': len(image_urls),
            'gravatar_consistency': len(set(gravatar_hashes)) == 1 if gravatar_hashes else False
        }
    
    def _analyze_social_patterns(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze social engagement patterns."""
        followers = []
        following = []
        activity_levels = []
        
        for profile in profiles:
            metadata = profile.get('metadata', {})
            
            follower_count = metadata.get('follower_count')
            following_count = metadata.get('following_count')
            
            if follower_count is not None:
                try:
                    followers.append(int(follower_count))
                except:
                    pass
            
            if following_count is not None:
                try:
                    following.append(int(following_count))
                except:
                    pass
        
        score = 0.0
        patterns = []
        
        # Analyze follower patterns
        if len(followers) >= 2:
            follower_variance = np.var(followers) if len(followers) > 1 else 0
            avg_followers = np.mean(followers)
            
            # Low variance suggests similar engagement levels
            if follower_variance < avg_followers * 0.5:
                score += 0.3
                patterns.append(f"Similar follower counts: {followers}")
        
        # Analyze following patterns
        if len(following) >= 2:
            following_variance = np.var(following) if len(following) > 1 else 0
            avg_following = np.mean(following)
            
            if following_variance < avg_following * 0.5:
                score += 0.3
                patterns.append(f"Similar following counts: {following}")
        
        return {
            'score': min(score, 1.0),
            'patterns': patterns,
            'follower_data': followers,
            'following_data': following
        }
    
    def _analyze_location_similarity(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze geographical location consistency."""
        locations = []
        
        for profile in profiles:
            metadata = profile.get('metadata', {})
            location = metadata.get('location') or ''
            if isinstance(location, str):
                location = location.strip()
            if location and len(location) > 2:
                locations.append(location.lower())
        
        if len(locations) < 2:
            return {'score': 0.0, 'locations': [], 'consistency': 'insufficient_data'}
        
        # Check for exact matches
        unique_locations = list(set(locations))
        if len(unique_locations) == 1:
            return {
                'score': 1.0,
                'locations': locations,
                'consistency': 'identical'
            }
        
        # Check for partial matches (city, state, country components)
        similarities = []
        for i in range(len(locations)):
            for j in range(i + 1, len(locations)):
                sim = fuzz.partial_ratio(locations[i], locations[j]) / 100.0
                similarities.append(sim)
        
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0.0
        
        consistency = 'conflicting'
        if avg_similarity > 0.8:
            consistency = 'similar'
        elif avg_similarity > 0.5:
            consistency = 'partial'
        
        return {
            'score': avg_similarity,
            'locations': unique_locations,
            'consistency': consistency
        }
    
    def _calculate_weighted_confidence(self, analysis_results: Dict[str, Any]) -> float:
        """Calculate weighted confidence score from all analysis factors."""
        total_weighted_score = 0.0
        total_weight = 0.0
        
        for factor, weight in self.weights.items():
            if factor in analysis_results:
                score = analysis_results[factor].get('score', 0.0)
                total_weighted_score += score * weight
                total_weight += weight
        
        base_confidence = total_weighted_score / total_weight if total_weight > 0 else 0.0
        
        # Apply bonuses and penalties
        bonuses = 0.0
        penalties = 0.0
        
        # Bonus for data richness
        metadata_fields = analysis_results.get('metadata_consistency', {}).get('total_metadata_fields', 0)
        if metadata_fields > 10:
            bonuses += 0.05
        elif metadata_fields > 5:
            bonuses += 0.02
        
        # Penalty for conflicts
        conflicts = len(analysis_results.get('metadata_consistency', {}).get('conflicting_fields', []))
        if conflicts > 2:
            penalties += 0.1
        elif conflicts > 0:
            penalties += 0.05
        
        final_confidence = base_confidence + bonuses - penalties
        return max(0.0, min(1.0, final_confidence))
    
    def _determine_strength(self, confidence: float) -> str:
        """Determine correlation strength category."""
        if confidence >= 0.85:
            return 'very_strong'
        elif confidence >= 0.70:
            return 'strong'
        elif confidence >= 0.55:
            return 'moderate'
        elif confidence >= 0.35:
            return 'weak'
        else:
            return 'very_weak'
    
    def _generate_detailed_reasoning(self, profiles: List[Dict[str, Any]], 
                                   analysis_results: Dict[str, Any]) -> List[str]:
        """Generate detailed human-readable reasoning."""
        reasoning = []
        
        # Profile overview
        platforms = [p['platform'] for p in profiles]
        reasoning.append(f"Analyzed {len(profiles)} profiles across platforms: {', '.join(platforms)}")
        
        # Username analysis
        username_score = analysis_results.get('username_similarity', {}).get('score', 0)
        if username_score > 0.8:
            reasoning.append("Very strong username similarity patterns detected")
        elif username_score > 0.6:
            reasoning.append("Good username similarity with possible variations")
        elif username_score > 0.3:
            reasoning.append("Some username similarity detected")
        else:
            reasoning.append("Usernames show significant differences")
        
        # Metadata consistency
        metadata_analysis = analysis_results.get('metadata_consistency', {})
        consistent_fields = len(metadata_analysis.get('consistent_fields', []))
        conflicting_fields = len(metadata_analysis.get('conflicting_fields', []))
        
        if consistent_fields > conflicting_fields:
            reasoning.append(f"Metadata shows good consistency across {consistent_fields} fields")
        elif conflicting_fields > 0:
            reasoning.append(f"Found {conflicting_fields} conflicting metadata fields")
        
        # Temporal patterns
        temporal_analysis = analysis_results.get('temporal_patterns', {})
        if temporal_analysis.get('score', 0) > 0.7:
            reasoning.append("Account creation dates suggest coordinated registration")
        
        # Image analysis
        image_analysis = analysis_results.get('image_similarity', {})
        if image_analysis.get('gravatar_consistency'):
            reasoning.append("Identical Gravatar hash indicates same email address")
        
        # Bio similarity
        bio_score = analysis_results.get('bio_similarity', {}).get('score', 0)
        if bio_score > 0.7:
            reasoning.append("Biographical information shows strong overlap")
        elif bio_score > 0.4:
            reasoning.append("Some biographical similarities detected")
        
        return reasoning[:8]  # Limit to most relevant points
    
    def _generate_recommendations(self, profiles: List[Dict[str, Any]], 
                                analysis_results: Dict[str, Any], confidence: float) -> List[str]:
        """Generate actionable recommendations based on analysis."""
        recommendations = []
        
        if confidence >= 0.8:
            recommendations.append("Very high confidence - profiles likely belong to the same person")
            recommendations.append("Consider this sufficient evidence for identity correlation")
        elif confidence >= 0.6:
            recommendations.append("Good confidence level - profiles probably belong to the same person")
            recommendations.append("Additional verification recommended for high-stakes decisions")
        elif confidence >= 0.4:
            recommendations.append("Moderate confidence - some correlation indicators present")
            recommendations.append("Gather additional data points or verification methods")
        else:
            recommendations.append("Low confidence - limited evidence of correlation")
            recommendations.append("Profiles may belong to different individuals")
        
        # Specific recommendations based on analysis
        metadata_fields = analysis_results.get('metadata_consistency', {}).get('total_metadata_fields', 0)
        if metadata_fields < 5:
            recommendations.append("Limited metadata available - try searching additional platforms")
        
        conflicts = len(analysis_results.get('metadata_consistency', {}).get('conflicting_fields', []))
        if conflicts > 0:
            recommendations.append("Investigate conflicting metadata for data quality issues")
        
        return recommendations[:5]
    
    def _identify_conflicts(self, profiles: List[Dict[str, Any]], 
                          analysis_results: Dict[str, Any]) -> List[str]:
        """Identify potential conflicts in the correlation."""
        conflicts = []
        
        # Get conflicting metadata fields
        metadata_conflicts = analysis_results.get('metadata_consistency', {}).get('conflicting_fields', [])
        conflicts.extend(metadata_conflicts)
        
        # Check location conflicts
        location_analysis = analysis_results.get('location_similarity', {})
        if location_analysis.get('consistency') == 'conflicting':
            locations = location_analysis.get('locations', [])
            conflicts.append(f"Conflicting locations: {', '.join(locations)}")
        
        # Check temporal conflicts
        temporal_score = analysis_results.get('temporal_patterns', {}).get('score', 0)
        if temporal_score < 0.3:
            conflicts.append("Significant time gaps between account creation dates")
        
        return conflicts[:5]
    
    def _summarize_metadata(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize metadata availability and quality."""
        metadata_summary = {
            'total_profiles': len(profiles),
            'profiles_with_metadata': 0,
            'available_fields': set(),
            'data_quality_score': 0.0
        }
        
        field_counts = {}
        
        for profile in profiles:
            metadata = profile.get('metadata', {})
            if metadata:
                metadata_summary['profiles_with_metadata'] += 1
                
                for field, value in metadata.items():
                    if value and str(value).strip():
                        metadata_summary['available_fields'].add(field)
                        field_counts[field] = field_counts.get(field, 0) + 1
        
        # Convert set to list for JSON serialization
        metadata_summary['available_fields'] = list(metadata_summary['available_fields'])
        
        # Calculate data quality score
        if len(profiles) > 0:
            completeness = metadata_summary['profiles_with_metadata'] / len(profiles)
            richness = len(metadata_summary['available_fields']) / 15  # Out of ~15 possible fields
            metadata_summary['data_quality_score'] = min(1.0, (completeness + richness) / 2)
        
        metadata_summary['field_coverage'] = field_counts
        
        return metadata_summary
    
    def _calculate_data_richness(self, profiles: List[Dict[str, Any]]) -> float:
        """Calculate how much useful data is available."""
        total_fields = 0
        filled_fields = 0
        
        for profile in profiles:
            metadata = profile.get('metadata', {})
            for value in metadata.values():
                total_fields += 1
                if value and str(value).strip():
                    filled_fields += 1
        
        return filled_fields / total_fields if total_fields > 0 else 0.0