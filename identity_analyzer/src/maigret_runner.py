import subprocess
import json
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging
import os
import shutil


class MaigretRunner:
    """Clean Maigret CLI-based integration for username search and analysis."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.reports_dir = Path.cwd() / "reports"
        self.reports_dir.mkdir(exist_ok=True)
        
        # Check if Maigret is available
        if not self._check_maigret_available():
            raise RuntimeError("Maigret is not available. Please install with: pip install maigret")
    
    def _check_maigret_available(self) -> bool:
        """Check if Maigret CLI is available."""
        try:
            result = subprocess.run(['maigret', '--version'], 
                                  capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def search_username(self, username: str, max_sites: int = 20, timeout: int = 15) -> Dict[str, Any]:
        """
        Search for username across platforms using Maigret CLI.
        
        Args:
            username: Username to search for
            max_sites: Maximum number of sites to check (uses --top-sites)
            timeout: Timeout in seconds for the search
            
        Returns:
            Dictionary with search results and rich metadata
        """
        if not username or not username.strip():
            raise ValueError("Username cannot be empty")
        
        username = username.strip()
        
        try:
            self.logger.info(f"Starting Maigret search for '{username}' across top {max_sites} sites")
            
            # Build optimized Maigret command with shorter timeouts
            cmd = [
                'maigret', username,
                '-J', 'simple',  # JSON output format
                '--top-sites', str(min(max_sites, 20)),  # Limit to max 20 sites for speed
                '--timeout', '5',  # Shorter per-site timeout
                '--no-progressbar',  # Disable progress bar for cleaner output
                '--no-autoupdate',  # Skip database update for speed
                '--retries', '1'  # Reduce retries for speed
            ]
            
            # Run Maigret CLI command with shorter overall timeout
            start_time = time.time()
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,  # Use exact timeout
                cwd=str(self.reports_dir.parent)  # Run from project root
            )
            execution_time = time.time() - start_time
            
            # Check if command succeeded
            if result.returncode != 0:
                self.logger.error(f"Maigret command failed: {result.stderr}")
                return {
                    'username': username,
                    'profiles': [],
                    'total_found': 0,
                    'sites_checked': 0,
                    'success': False,
                    'error': f"Maigret execution failed: {result.stderr}"
                }
            
            # Parse JSON output
            json_report_path = self.reports_dir / f"report_{username}_simple.json"
            if not json_report_path.exists():
                self.logger.error(f"Expected JSON report not found: {json_report_path}")
                return {
                    'username': username,
                    'profiles': [],
                    'total_found': 0,
                    'sites_checked': 0,
                    'success': False,
                    'error': "JSON report file not generated"
                }
            
            # Load and parse JSON results
            profiles = self._parse_maigret_json(json_report_path, username)
            
            self.logger.info(f"Found {len(profiles)} profiles for '{username}' in {execution_time:.1f}s")
            
            # Clean up report file
            try:
                json_report_path.unlink()
            except:
                pass  # Ignore cleanup errors
            
            return {
                'username': username,
                'profiles': profiles,
                'total_found': len(profiles),
                'sites_checked': max_sites,
                'success': True,
                'execution_time': execution_time,
                'raw_output': result.stdout
            }
            
        except subprocess.TimeoutExpired:
            self.logger.error(f"Maigret search timed out after {timeout}s")
            return {
                'username': username,
                'profiles': [],
                'total_found': 0,
                'sites_checked': 0,
                'success': False,
                'error': f"Search timed out after {timeout} seconds"
            }
        except Exception as e:
            self.logger.error(f"Search failed for '{username}': {e}")
            return {
                'username': username,
                'profiles': [],
                'total_found': 0,
                'sites_checked': 0,
                'success': False,
                'error': str(e)
            }
    
    def _parse_maigret_json(self, json_path: Path, username: str) -> List[Dict[str, Any]]:
        """Parse Maigret JSON report and extract profile information."""
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            profiles = []
            for site_name, site_data in data.items():
                # Check if this site had a successful match
                status = site_data.get('status', {})
                if status and status.get('status') == 'Claimed':
                    # Extract all available metadata
                    profile = {
                        'platform': site_name,
                        'username': username,
                        'url': status.get('url', site_data.get('url_user', '')),
                        'status': 'found',
                        'response_time': None,
                        'metadata': {
                            'http_status': site_data.get('http_status'),
                            'site_rank': site_data.get('rank'),
                            'tags': status.get('tags', []),
                            'ids': status.get('ids', {}),
                            'site_info': {
                                'main_url': site_data.get('url_main', ''),
                                'alexa_rank': site_data.get('site', {}).get('alexaRank'),
                                'check_type': site_data.get('site', {}).get('checkType'),
                                'tags': site_data.get('site', {}).get('tags', [])
                            }
                        }
                    }
                    
                    # Extract rich profile data from IDs
                    ids = status.get('ids', {})
                    if ids:
                        profile['metadata'].update({
                            'user_id': ids.get('uid'),
                            'display_name': ids.get('fullname') or ids.get('username'),
                            'profile_image': ids.get('image'),
                            'created_at': ids.get('created_at'),
                            'follower_count': ids.get('follower_count'),
                            'following_count': ids.get('following_count'),
                            'bio': ids.get('bio'),
                            'location': ids.get('location'),
                            'gravatar_url': ids.get('gravatar_url'),
                            'email_hash': ids.get('gravatar_email_md5_hash')
                        })
                    
                    profiles.append(profile)
            
            return profiles
            
        except Exception as e:
            self.logger.error(f"Failed to parse JSON report {json_path}: {e}")
            return []
    
    def get_site_count(self) -> int:
        """Get estimated site count from Maigret database."""
        try:
            # Run a quick command to get database info
            result = subprocess.run(['maigret', '--stats'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0 and '3154 sites' in result.stdout:
                return 3154
            return 3000  # Reasonable default
        except:
            return 3000
    
    def get_top_sites(self, count: int = 20) -> List[str]:
        """Get list of top sites that Maigret would check."""
        # Common top sites that Maigret typically finds results on
        return [
            'GitHub', 'Instagram', 'YouTube', 'Facebook', 'Twitter',
            'Reddit', 'LinkedIn', 'Wikipedia', 'WordPressOrg', 'Medium',
            'DeviantArt', 'Flickr', 'Steam', 'TikTok', 'Twitch',
            'GitLab', 'Behance', 'Pinterest', 'Telegram', 'Keybase'
        ][:count]


# Utility functions for the runner
def run_search(username: str, max_sites: int = 20, timeout: int = 15) -> Dict[str, Any]:
    """Simple synchronous wrapper for Maigret search with optimized defaults."""
    try:
        runner = MaigretRunner()
        return runner.search_username(username, min(max_sites, 20), min(timeout, 15))
    except Exception as e:
        return {
            'username': username,
            'profiles': [],
            'total_found': 0,
            'sites_checked': 0,
            'success': False,
            'error': f"Runner initialization failed: {str(e)}"
        }


if __name__ == "__main__":
    # Test the runner
    logging.basicConfig(level=logging.INFO)
    
    test_username = "testuser"
    print(f"Testing Maigret integration with username: {test_username}")
    
    results = run_search(test_username, max_sites=10)
    print(f"Results: {results}")