import asyncio
import json
import os
import subprocess
import sys
from typing import List, Dict, Any

# We will use python module invocation to avoid PATH resolution issues
SHERLOCK_MODULE = "sherlock_project"
MAIGRET_MODULE = "maigret"

class OsintRunner:
    def __init__(self, username: str, max_sites: int = None, site_filter: str = None):
        self.username = username
        self.max_sites = max_sites
        self.site_filter = site_filter
        self.processes: List[asyncio.subprocess.Process] = []
        self._stop_event = asyncio.Event()

    async def run_all(self) -> List[Dict[str, Any]]:
        # Run in parallel
        results = await asyncio.gather(
            self.run_sherlock(),
            self.run_maigret(),
            return_exceptions=True
        )
        
        profiles = []
        # Process Sherlock results
        if not isinstance(results[0], Exception):
            profiles.extend(results[0])
            
        # Process Maigret results
        if not isinstance(results[1], Exception):
            profiles.extend(results[1])
            
        # Deduplicate by URL
        seen_urls = set()
        unique_profiles = []
        for p in profiles:
            if p['url'] not in seen_urls:
                seen_urls.add(p['url'])
                unique_profiles.append(p)
                
        return unique_profiles

    def stop(self):
        """Signal all running subprocesses to terminate."""
        self._stop_event.set()
        for p in self.processes:
            try:
                p.terminate()
            except Exception:
                pass

    async def run_sherlock(self) -> List[Dict[str, Any]]:
        if self._stop_event.is_set():
            return []
            
        # We will use subprocess via asyncio to prevent blocking
        # Note: Sherlock natively doesn't have an easy JSON output to stdout. 
        # We'll read its standard output lines.
        # We will use the pip-installed sherlock command
        cmd = [sys.executable, "-m", SHERLOCK_MODULE, self.username, "--print-found", "--timeout", "10"]
        # We won't use site_filter or max_sites for sherlock right now to keep it simple,
        # but could append '--site' flags if needed.
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        self.processes.append(process)

        # Wait for completion or stop signal
        stdout, stderr = await process.communicate()
        if stderr:
            print(f"Sherlock error: {stderr.decode()}")
        
        if self._stop_event.is_set():
            return []

        profiles = []
        if stdout:
            lines = stdout.decode().split('\n')
            for line in lines:
                if 'http' in line:
                    # Sherlock output is typically like "[+] Platform: https://url"
                    parts = line.split(': ', 1)
                    if len(parts) == 2:
                        platform_part = parts[0].replace('[+]', '').strip()
                        url = parts[1].strip()
                        profiles.append({
                            "platform": platform_part,
                            "url": url,
                            "username": self.username,
                            "source": "sherlock",
                            "metadata": {}
                        })
        return profiles

    async def run_maigret(self) -> List[Dict[str, Any]]:
        if self._stop_event.is_set():
            return []
            
        # We will tell maigret to output JSON
        # We will use the pip-installed maigret command
        cmd = [
            sys.executable, "-m", MAIGRET_MODULE, self.username, 
            "-J", "simple",
            "--timeout", "10",
            "--no-progressbar",
            "--no-autoupdate"
        ]
        
        if self.max_sites:
            cmd.extend(["--top-sites", str(self.max_sites)])
        else:
            # Default to top 50 if max_sites is not provided to prevent very long runs
            cmd.extend(["--top-sites", "50"])
            
        if self.site_filter:
            # Note: maigret uses --site to filter specific sites
            # we can pass multiple --site flags if comma separated
            sites = self.site_filter.split(',')
            for site in sites:
                cmd.extend(["--site", site.strip()])

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        self.processes.append(process)

        # Wait for completion or stop signal
        stdout, stderr = await process.communicate()
        if stderr:
            print(f"Maigret error: {stderr.decode()}")
        
        if self._stop_event.is_set():
            return []

        # Read JSON report if it exists
        profiles = []
        # Maigret saves to reports/report_<username>.json typically if --json is used, or cwd. 
        # Actually simple JSON output often goes to report_<username>.json
        expected_json_path = f"report_{self.username}.json"
        
        # Maigret sometimes creates a folder 'reports'
        reports_dir_json = f"reports/report_{self.username}.json"
        
        json_path = None
        if os.path.exists(expected_json_path):
            json_path = expected_json_path
        elif os.path.exists(reports_dir_json):
            json_path = reports_dir_json
            
        if json_path:
            with open(json_path, 'r') as f:
                try:
                    data = json.load(f)
                    user_data = data.get(self.username, {})
                    for platform, details in user_data.items():
                        # Some items are not found
                        if details.get("status", {}).get("is_found"):
                            profiles.append({
                                "platform": platform,
                                "url": details.get("url_user", ""),
                                "username": self.username,
                                "source": "maigret",
                                "metadata": details
                            })
                except json.JSONDecodeError:
                    pass
            # Clean up
            try:
                os.remove(json_path)
            except:
                pass

        return profiles


async def run_multi_username(
    usernames: List[str],
    max_sites: int = None,
    site_filter: str = None,
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Run OSINT tools for multiple usernames concurrently.
    Returns a dict of {username: [profiles]}.
    """
    runners = {}
    for username in usernames:
        runners[username] = OsintRunner(
            username=username,
            max_sites=max_sites,
            site_filter=site_filter,
        )

    # Run all usernames in parallel
    tasks = {
        username: runner.run_all()
        for username, runner in runners.items()
    }
    
    results = {}
    gathered = await asyncio.gather(
        *[tasks[u] for u in usernames],
        return_exceptions=True,
    )
    
    for username, result in zip(usernames, gathered):
        if isinstance(result, Exception):
            print(f"Error running OSINT for {username}: {result}")
            results[username] = []
        else:
            results[username] = result

    return results
