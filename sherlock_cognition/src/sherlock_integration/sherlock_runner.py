import os
import sys
import subprocess
import tempfile
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging
import re
from urllib.parse import urlparse


class SherlockRunner:
    """
    Wrapper for Sherlock OSINT tool to execute searches and parse results.
    Integrates with existing Sherlock installation for username discovery.
    """
    
    def __init__(self, sherlock_path: Optional[str] = None, timeout: int = 300):
        self.timeout = timeout
        self.logger = logging.getLogger(__name__)
        
        # Try to auto-detect Sherlock path
        if sherlock_path:
            self.sherlock_path = Path(sherlock_path)
        else:
            self.sherlock_path = self._find_sherlock_installation()
            
        if not self.sherlock_path:
            raise RuntimeError("Sherlock installation not found. Please provide sherlock_path parameter.")
            
        self.logger.info(f"Using Sherlock installation at: {self.sherlock_path}")
    
    def _find_sherlock_installation(self) -> Optional[Path]:
        """Auto-detect Sherlock installation in common locations."""
        
        # First check if sherlock is available globally
        try:
            result = subprocess.run(['which', 'sherlock'], capture_output=True, text=True)
            if result.returncode == 0:
                # Return a special marker for global installation
                return Path("GLOBAL_SHERLOCK_INSTALLATION")
        except Exception:
            pass
        
        # Check relative to current directory (parent directory structure)
        current_dir = Path.cwd()
        possible_paths = [
            current_dir.parent / "sherlock",  # ../sherlock
            Path("/Users/harshilagarwal/Desktop/OSINT/sherlock"),  # Absolute path from user's setup
            current_dir / "sherlock",  # ./sherlock
            Path.home() / "sherlock",  # ~/sherlock
            Path("/opt/sherlock"),  # System installation
        ]
        
        for path in possible_paths:
            if self._is_valid_sherlock_dir(path):
                return path
            
        return None
    
    def _is_valid_sherlock_dir(self, path: Path) -> bool:
        """Check if a directory contains a valid Sherlock installation."""
        if not path.exists():
            return False
            
        # Check for key Sherlock files
        required_files = [
            "sherlock_project/sherlock.py",
            "sherlock_project/__init__.py",
            "sherlock_project/resources/data.json"
        ]
        
        return all((path / file).exists() for file in required_files)
    
    def run_search(self, username: str, max_sites: Optional[int] = None) -> Dict[str, Any]:
        """
        Run Sherlock search on a username.
        
        Args:
            username: Username to search for
            max_sites: Maximum number of sites to check (Sherlock doesn't directly support this)
            
        Returns:
            Dictionary containing search results and metadata
        """
        if not username or not username.strip():
            raise ValueError("Username cannot be empty")
            
        username = username.strip()
        
        # Create temporary directory for results
        with tempfile.TemporaryDirectory() as temp_dir:
            output_file = Path(temp_dir) / f"{username}_sherlock_results.txt"
            
            # Build Sherlock command based on installation type
            if str(self.sherlock_path) == "GLOBAL_SHERLOCK_INSTALLATION":
                # Use global sherlock command
                cmd = [
                    "sherlock", 
                    username,
                    "--print-all",
                    "--timeout", "10"
                ]
                working_dir = None
                env = os.environ.copy()
            else:
                # Use local sherlock installation
                cmd = [
                    sys.executable,
                    str(self.sherlock_path / "sherlock_project" / "sherlock.py"),
                    username,
                    "--print-all", 
                    "--timeout", "10"
                ]
                working_dir = str(self.sherlock_path)
                env = os.environ.copy()
                env['PYTHONPATH'] = str(self.sherlock_path) + ':' + env.get('PYTHONPATH', '')
            
            try:
                self.logger.info(f"Starting Sherlock search for: {username}")
                self.logger.info(f"Command: {' '.join(cmd)}")
                
                # Run Sherlock with timeout and capture output to file
                with open(output_file, 'w') as f:
                    result = subprocess.run(
                        cmd,
                        stdout=f,
                        stderr=subprocess.PIPE,
                        text=True,
                        timeout=self.timeout,
                        cwd=working_dir,
                        env=env
                    )
                
                self.logger.info(f"Sherlock search completed with return code: {result.returncode}")
                
                # Parse results
                search_results = self._parse_results(output_file, username, max_sites)
                
                # Add metadata
                search_results['metadata'] = {
                    'username': username,
                    'sherlock_return_code': result.returncode,
                    'max_sites_requested': max_sites,
                    'sherlock_path': str(self.sherlock_path),
                    'command_executed': ' '.join(cmd),
                    'stdout': result.stdout[:1000] if result.stdout else None,
                    'stderr': result.stderr[:1000] if result.stderr else None
                }
                
                return search_results
                
            except subprocess.TimeoutExpired:
                self.logger.error(f"Sherlock search timed out for username: {username}")
                return self._create_empty_result(username, "Search timed out")
                
            except Exception as e:
                self.logger.error(f"Error running Sherlock search: {e}")
                return self._create_empty_result(username, f"Search failed: {str(e)}")
    
    def _parse_results(self, output_file: Path, username: str, max_sites: Optional[int] = None) -> Dict[str, Any]:
        """Parse Sherlock text output file."""
        try:
            if not output_file.exists():
                self.logger.warning(f"Sherlock output file not found: {output_file}")
                return self._create_empty_result(username, "No output file generated")
            
            with open(output_file, 'r', encoding='utf-8') as f:
                output_text = f.read()
            
            # Extract URLs from the output
            profiles = []
            
            # Parse text output looking for [+] lines with URLs
            for line in output_text.split('\n'):
                line = line.strip()
                if line.startswith('[+] ') and ': http' in line:
                    # Parse format: "[+] SiteName: https://example.com/username"
                    try:
                        # Split on the first ': ' to separate site name and URL
                        parts = line[4:].split(': ', 1)  # Remove '[+] ' prefix
                        if len(parts) == 2:
                            site_name = parts[0].strip()
                            url = parts[1].strip()
                            
                            if url.startswith('http'):
                                profile = self._extract_profile_info_from_text(site_name, url, username)
                                profiles.append(profile)
                    except Exception as e:
                        self.logger.debug(f"Error parsing line: {line} - {e}")
                        continue
            
            # Apply max_sites limit if specified
            if max_sites and len(profiles) > max_sites:
                profiles = profiles[:max_sites]
                self.logger.info(f"Limited results to {max_sites} profiles")
            
            self.logger.info(f"Parsed {len(profiles)} profiles for {username}")
            
            return {
                'profiles': profiles,
                'total_found': len(profiles),
                'raw_data': {'output_text': output_text}
            }
            
        except Exception as e:
            self.logger.error(f"Error parsing results: {e}")
            return self._create_empty_result(username, f"Parsing error: {str(e)}")
    
    def _extract_profile_info(self, site_name: str, site_info: Dict, username: str) -> Dict[str, Any]:
        """Extract standardized profile information from site data."""
        profile = {
            'platform': self._normalize_platform_name(site_name),
            'username': username,
            'url': site_info.get('url_user', ''),
            'profile_url': site_info.get('url_user', ''),
            'exists': True,
            'bio': None,  # Will be filled by profile extractor
            'location': None,  # Will be filled by profile extractor
            'profile_image_url': None,  # Will be filled by profile extractor
            'additional_info': {}
        }
        
        # Extract additional metadata if available
        if 'url_main' in site_info:
            profile['additional_info']['main_url'] = site_info['url_main']
            
        # Extract status information
        status_info = site_info.get('status', {})
        if status_info:
            profile['additional_info']['status'] = status_info
            
        # Extract any other metadata
        for key, value in site_info.items():
            if key not in ['url_user', 'url_main', 'status'] and value:
                profile['additional_info'][key] = value
        
        return profile
    
    def _extract_profile_info_from_text(self, site_name: str, url: str, username: str) -> Dict[str, Any]:
        """Extract standardized profile information from text output."""
        profile = {
            'platform': self._normalize_platform_name(site_name),
            'username': username,
            'url': url,
            'profile_url': url,
            'exists': True,
            'bio': None,  # Will be filled by profile extractor
            'location': None,  # Will be filled by profile extractor
            'profile_image_url': None,  # Will be filled by profile extractor
            'additional_info': {
                'site_name': site_name
            }
        }
        
        return profile
    
    def _normalize_platform_name(self, site_name: str) -> str:
        """Normalize platform names for consistency."""
        # Common platform name mappings
        name_mappings = {
            'github': 'GitHub',
            'twitter': 'Twitter',
            'instagram': 'Instagram',
            'linkedin': 'LinkedIn',
            'facebook': 'Facebook',
            'youtube': 'YouTube',
            'reddit': 'Reddit',
            'tiktok': 'TikTok',
            'telegram': 'Telegram',
            'discord': 'Discord',
            'twitch': 'Twitch',
            'steam': 'Steam',
            'deviantart': 'DeviantArt',
            'behance': 'Behance',
            'dribbble': 'Dribbble',
            'medium': 'Medium',
            'flickr': 'Flickr',
            'vimeo': 'Vimeo',
            'soundcloud': 'SoundCloud',
            'spotify': 'Spotify',
            'pinterest': 'Pinterest',
            'tumblr': 'Tumblr'
        }
        
        site_lower = site_name.lower()
        return name_mappings.get(site_lower, site_name.title())
    
    def _create_empty_result(self, username: str, reason: str) -> Dict[str, Any]:
        """Create empty result structure with error information."""
        return {
            'profiles': [],
            'total_found': 0,
            'raw_data': {},
            'metadata': {
                'username': username,
                'error': reason,
                'sherlock_return_code': -1
            }
        }
    
    def get_supported_sites(self) -> List[str]:
        """Get list of sites supported by Sherlock."""
        try:
            data_file = self.sherlock_path / "sherlock_project" / "resources" / "data.json"
            if data_file.exists():
                with open(data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return list(data.keys())
        except Exception as e:
            self.logger.error(f"Error getting supported sites: {e}")
        
        return []
    
    def get_site_count(self) -> int:
        """Get the number of supported sites."""
        return len(self.get_supported_sites())


# Example usage and testing function
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    try:
        runner = SherlockRunner()
        print(f"Sherlock path: {runner.sherlock_path}")
        print(f"Supported sites: {runner.get_site_count()}")
        
        # Test search (uncomment to test with a real username)
        # results = runner.run_search("testuser123", max_sites=10)
        # print(f"Found {results['total_found']} profiles")
        # for profile in results['profiles']:
        #     print(f"- {profile['platform']}: {profile['url']}")
    
    except Exception as e:
        print(f"Sherlock runner test failed: {e}")
        print("Make sure Sherlock is installed and accessible")