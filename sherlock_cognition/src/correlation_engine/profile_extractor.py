import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Optional, Any
import logging
import time
import re
from urllib.parse import urlparse, urljoin


class ProfileExtractor:
    """
    Extracts detailed profile information from social media profiles.
    Attempts to gather bio, location, profile image, and other metadata.
    """
    
    def __init__(self, timeout: int = 10, delay: float = 1.0):
        self.timeout = timeout
        self.delay = delay  # Rate limiting
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.logger = logging.getLogger(__name__)
        
        # Simple selectors for common platforms
        self.platform_selectors = {
            'GitHub': {
                'bio': ['[data-bio-text]', '.p-note', '.user-profile-bio'],
                'location': ['[data-location]', '.vcard-detail[aria-label="Location"]'],
                'avatar': ['.avatar', '.avatar-user'],
                'name': ['.p-name', '.vcard-fullname']
            },
            'Twitter': {
                'bio': ['[data-testid="UserDescription"]', '.profile-description'],
                'location': ['[data-testid="UserLocation"]', '.profile-location'],
                'avatar': ['[data-testid="UserAvatar"] img', '.profile-picture img'],
                'name': ['[data-testid="UserName"]', '.profile-name']
            },
            'Instagram': {
                'bio': ['.-vDIg', '.rhpdm'],
                'avatar': ['._6q-tv img', '.be6sR img'],
                'name': ['.rhpdm', '.-vDIg .Xux9 .rhpdm']
            },
            'LinkedIn': {
                'bio': ['.pv-text-details__left-panel .text-body-medium'],
                'location': ['.pv-text-details__left-panel .text-body-small'],
                'avatar': ['.pv-top-card-profile-picture__image'],
                'name': ['.text-heading-xlarge']
            },
            'default': {
                'bio': ['meta[name="description"]', '.bio', '.description', '.about'],
                'avatar': ['img[alt*="profile"]', 'img[alt*="avatar"]', '.profile-img', '.avatar'],
                'name': ['.name', '.username', '.profile-name', 'h1', 'h2'],
                'location': ['.location', '.geo', '.address']
            }
        }
    
    def extract_profile_details(self, profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Extract detailed information from a list of profile URLs.
        
        Args:
            profiles: List of profile dictionaries from Maigret
            
        Returns:
            Enhanced profiles with extracted metadata
        """
        enhanced_profiles = []
        
        for profile in profiles:
            try:
                enhanced_profile = self._extract_single_profile(profile)
                enhanced_profiles.append(enhanced_profile)
                
                # Rate limiting
                time.sleep(self.delay)
                
            except Exception as e:
                self.logger.error(f"Error extracting profile {profile.get('url', 'unknown')}: {e}")
                # Keep original profile even if enhancement fails
                enhanced_profiles.append(profile)
        
        return enhanced_profiles
    
    def _extract_single_profile(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Extract details from a single profile URL."""
        enhanced_profile = profile.copy()
        
        url = profile.get('url') or profile.get('profile_url', '')
        if not url:
            self.logger.warning("No URL found in profile")
            return enhanced_profile
        
        try:
            # Fetch page content
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Determine platform-specific selectors
            platform = profile.get('platform', 'default')
            selectors = self.platform_selectors.get(platform, self.platform_selectors['default'])
            
            # Extract information
            bio = self._extract_text(soup, selectors.get('bio', []))
            location = self._extract_text(soup, selectors.get('location', []))
            name = self._extract_text(soup, selectors.get('name', []))
            avatar_url = self._extract_image_url(soup, selectors.get('avatar', []), url)
            
            # Update profile with extracted data
            if bio:
                enhanced_profile['bio'] = bio
            if location:
                enhanced_profile['location'] = location
            if name:
                enhanced_profile['display_name'] = name
            if avatar_url:
                enhanced_profile['profile_image_url'] = avatar_url
            
            # Extract additional metadata
            enhanced_profile['metadata'] = self._extract_metadata(soup, url)
            
            self.logger.info(f"Enhanced profile for {platform}: {url}")
            
        except requests.RequestException as e:
            self.logger.warning(f"Failed to fetch {url}: {e}")
            enhanced_profile['extraction_error'] = str(e)
            
        except Exception as e:
            self.logger.error(f"Error processing {url}: {e}")
            enhanced_profile['extraction_error'] = str(e)
        
        return enhanced_profile
    
    def _extract_text(self, soup: BeautifulSoup, selectors: List[str]) -> Optional[str]:
        """Extract text using CSS selectors."""
        for selector in selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    # Handle meta tags
                    if element.name == 'meta':
                        return element.get('content', '').strip()
                    
                    # Get text content
                    text = element.get_text(strip=True)
                    if text:
                        return text
                        
            except Exception as e:
                self.logger.debug(f"Selector '{selector}' failed: {e}")
        
        return None
    
    def _extract_image_url(self, soup: BeautifulSoup, selectors: List[str], base_url: str) -> Optional[str]:
        """Extract image URL using CSS selectors."""
        for selector in selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    # Get src or data-src attributes
                    img_url = element.get('src') or element.get('data-src') or element.get('data-lazy')
                    
                    if img_url:
                        # Convert relative URLs to absolute
                        img_url = urljoin(base_url, img_url)
                        return img_url
                        
            except Exception as e:
                self.logger.debug(f"Image selector '{selector}' failed: {e}")
        
        return None
    
    def _extract_metadata(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Extract general metadata from the page."""
        metadata = {
            'title': None,
            'description': None,
            'keywords': [],
            'last_updated': None,
            'language': None,
            'domain': urlparse(url).netloc
        }
        
        try:
            # Page title
            title_tag = soup.find('title')
            if title_tag:
                metadata['title'] = title_tag.get_text(strip=True)
            
            # Meta description
            desc_tag = soup.find('meta', attrs={'name': 'description'})
            if desc_tag:
                metadata['description'] = desc_tag.get('content', '').strip()
            
            # Keywords
            keywords_tag = soup.find('meta', attrs={'name': 'keywords'})
            if keywords_tag:
                keywords = keywords_tag.get('content', '').strip()
                metadata['keywords'] = [k.strip() for k in keywords.split(',') if k.strip()]
            
            # Language
            html_tag = soup.find('html')
            if html_tag and html_tag.get('lang'):
                metadata['language'] = html_tag.get('lang')
            
            # Open Graph data
            og_tags = soup.find_all('meta', attrs={'property': re.compile(r'^og:')})
            og_data = {}
            for tag in og_tags:
                prop = tag.get('property', '').replace('og:', '')
                content = tag.get('content', '').strip()
                if prop and content:
                    og_data[prop] = content
            
            if og_data:
                metadata['open_graph'] = og_data
            
            # Twitter Card data
            twitter_tags = soup.find_all('meta', attrs={'name': re.compile(r'^twitter:')})
            twitter_data = {}
            for tag in twitter_tags:
                name = tag.get('name', '').replace('twitter:', '')
                content = tag.get('content', '').strip()
                if name and content:
                    twitter_data[name] = content
            
            if twitter_data:
                metadata['twitter_card'] = twitter_data
                
        except Exception as e:
            self.logger.error(f"Error extracting metadata: {e}")
        
        return {k: v for k, v in metadata.items() if v}  # Remove None values
    
    def clean_and_normalize_profiles(self, profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Clean and normalize profile data."""
        cleaned_profiles = []
        
        for profile in profiles:
            cleaned = {
                'platform': self._normalize_platform_name(profile.get('platform', '')),
                'username': profile.get('username', ''),
                'url': profile.get('url') or profile.get('profile_url', ''),
                'bio': self._clean_text(profile.get('bio')),
                'location': self._clean_text(profile.get('location')),
                'display_name': self._clean_text(profile.get('display_name')),
                'profile_image_url': profile.get('profile_image_url'),
                'additional_info': profile.get('additional_info', {}),
                'metadata': profile.get('metadata', {}),
                'extraction_error': profile.get('extraction_error')
            }
            
            # Remove empty fields
            cleaned = {k: v for k, v in cleaned.items() if v}
            cleaned_profiles.append(cleaned)
        
        return cleaned_profiles
    
    def _normalize_platform_name(self, platform: str) -> str:
        """Normalize platform names for consistency."""
        platform = platform.lower().strip()
        
        platform_mapping = {
            'github': 'GitHub',
            'twitter': 'Twitter',
            'instagram': 'Instagram',
            'linkedin': 'LinkedIn',
            'facebook': 'Facebook',
            'youtube': 'YouTube',
            'reddit': 'Reddit',
            'tiktok': 'TikTok',
            'telegram': 'Telegram'
        }
        
        return platform_mapping.get(platform, platform.title())
    
    def _clean_text(self, text: Optional[str]) -> Optional[str]:
        """Clean and normalize text content."""
        if not text:
            return None
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        # Remove very short or empty strings
        if len(text) < 2:
            return None
        
        # Truncate very long text
        if len(text) > 500:
            text = text[:497] + '...'
        
        return text


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    extractor = ProfileExtractor(timeout=5, delay=0.5)
    
    # Example profiles (mock data)
    sample_profiles = [
        {
            'platform': 'GitHub',
            'username': 'octocat',
            'url': 'https://github.com/octocat',
            'bio': None,
            'location': None,
            'profile_image_url': None
        }
    ]
    
    # Test extraction
    enhanced = extractor.extract_profile_details(sample_profiles)
    cleaned = extractor.clean_and_normalize_profiles(enhanced)
    
    for profile in cleaned:
        print(f"Platform: {profile['platform']}")
        print(f"Bio: {profile.get('bio', 'N/A')}")
        print(f"Location: {profile.get('location', 'N/A')}")
        print("---")