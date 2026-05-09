import asyncio
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging


class MaigretRunner:
    """
    Wrapper for Maigret OSINT tool to execute searches and parse results.
    Handles installation, execution, and result parsing.
    """
    
    def __init__(self, timeout: int = 300):
        self.timeout = timeout
        self.logger = logging.getLogger(__name__)
        
    def is_maigret_installed(self) -> bool:
        """Check if Maigret is installed and accessible."""
        try:
            result = subprocess.run(['maigret', '--version'], 
                                   capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def install_maigret(self) -> bool:
        """Install Maigret if not already installed."""
        if self.is_maigret_installed():
            self.logger.info("Maigret already installed")
            return True
            
        try:
            self.logger.info("Installing Maigret...")
            result = subprocess.run(['pip', 'install', 'maigret'], 
                                   capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                self.logger.info("Maigret installed successfully")
                return True
            else:
                self.logger.error(f"Failed to install Maigret: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.logger.error("Maigret installation timed out")
            return False
        except Exception as e:
            self.logger.error(f"Error installing Maigret: {e}")
            return False
    
    def run_search(self, username: str, max_sites: Optional[int] = 50) -> Dict[str, Any]:
        """
        Run Maigret search on a username.
        
        Args:
            username: Username to search for
            max_sites: Maximum number of sites to check
            
        Returns:
            Dictionary containing search results and metadata
        """
        if not username or not username.strip():
            raise ValueError("Username cannot be empty")
            
        # Ensure Maigret is installed
        if not self.install_maigret():
            raise RuntimeError("Failed to install or access Maigret")
        
        # Create temporary directory for results
        with tempfile.TemporaryDirectory() as temp_dir:
            output_file = Path(temp_dir) / f"{username}_results.json"
            
            # Build command
            cmd = [
                'maigret',
                username,
                '--json', str(output_file),
                '--timeout', '10',  # Per-site timeout
                '--no-color'
            ]
            
            if max_sites:
                cmd.extend(['--top-sites', str(max_sites)])
            
            try:
                self.logger.info(f"Starting Maigret search for: {username}")
                
                # Run Maigret with timeout
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    cwd=temp_dir
                )
                
                self.logger.info(f"Maigret search completed with return code: {result.returncode}")
                
                # Parse results
                search_results = self._parse_results(output_file, username)
                
                # Add metadata
                search_results['metadata'] = {
                    'username': username,
                    'maigret_return_code': result.returncode,
                    'max_sites_checked': max_sites,
                    'command_executed': ' '.join(cmd),
                    'stderr': result.stderr[:1000] if result.stderr else None  # Truncate for safety
                }
                
                return search_results
                
            except subprocess.TimeoutExpired:
                self.logger.error(f"Maigret search timed out for username: {username}")
                return self._create_empty_result(username, "Search timed out")
                
            except Exception as e:
                self.logger.error(f"Error running Maigret search: {e}")
                return self._create_empty_result(username, f"Search failed: {str(e)}")
    
    def _parse_results(self, output_file: Path, username: str) -> Dict[str, Any]:
        """Parse Maigret JSON output file."""
        try:
            if not output_file.exists():
                self.logger.warning(f"Maigret output file not found: {output_file}")
                return self._create_empty_result(username, "No output file generated")
            
            with open(output_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extract relevant information
            profiles = []
            
            # Maigret output structure: {username: {site_name: site_data}}
            user_data = data.get(username, {})
            
            for site_name, site_info in user_data.items():
                if isinstance(site_info, dict) and site_info.get('status') == 'found':
                    profile = self._extract_profile_info(site_name, site_info, username)
                    profiles.append(profile)
            
            self.logger.info(f"Parsed {len(profiles)} profiles for {username}")
            
            return {
                'profiles': profiles,
                'total_found': len(profiles),
                'raw_data': data
            }
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON output: {e}")
            return self._create_empty_result(username, "Invalid JSON output")
            
        except Exception as e:
            self.logger.error(f"Error parsing results: {e}")
            return self._create_empty_result(username, f"Parsing error: {str(e)}")
    
    def _extract_profile_info(self, site_name: str, site_info: Dict, username: str) -> Dict[str, Any]:
        """Extract standardized profile information from site data."""
        profile = {
            'platform': site_name,
            'username': username,
            'url': site_info.get('url_user', ''),
            'profile_url': site_info.get('url_user', ''),
            'exists': True,
            'bio': None,
            'location': None,
            'profile_image_url': None,
            'additional_info': {}
        }
        
        # Extract additional metadata if available
        if 'url_main' in site_info:
            profile['additional_info']['main_url'] = site_info['url_main']
            
        if 'response_time' in site_info:
            profile['additional_info']['response_time'] = site_info['response_time']
            
        if 'query_time' in site_info:
            profile['additional_info']['query_time'] = site_info['query_time']
        
        # Some sites may have extra data in 'metadata' or similar fields
        if 'metadata' in site_info:
            profile['additional_info'].update(site_info['metadata'])
        
        return profile
    
    def _create_empty_result(self, username: str, reason: str) -> Dict[str, Any]:
        """Create empty result structure with error information."""
        return {
            'profiles': [],
            'total_found': 0,
            'raw_data': {},
            'metadata': {
                'username': username,
                'error': reason,
                'maigret_return_code': -1
            }
        }
    
    def get_supported_sites(self) -> List[str]:
        """Get list of sites supported by Maigret."""
        try:
            if not self.is_maigret_installed():
                return []
                
            result = subprocess.run(['maigret', '--print-sites'], 
                                   capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                # Parse site names from output
                sites = []
                for line in result.stdout.split('\n'):
                    line = line.strip()
                    if line and not line.startswith('#'):
                        sites.append(line)
                return sites
            
        except Exception as e:
            self.logger.error(f"Error getting supported sites: {e}")
        
        return []


# Example usage and testing function
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    runner = MaigretRunner(timeout=60)  # 1 minute timeout for testing
    
    # Test installation
    print(f"Maigret installed: {runner.is_maigret_installed()}")
    
    # Test search (uncomment to test with a real username)
    # results = runner.run_search("testuser123", max_sites=10)
    # print(f"Found {results['total_found']} profiles")
    # for profile in results['profiles']:
    #     print(f"- {profile['platform']}: {profile['url']}")