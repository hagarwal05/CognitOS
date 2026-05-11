import asyncio
import json
import os
import re
import subprocess
import sys
from typing import List, Dict, Any

import aiohttp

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
        else:
            print(f"Sherlock error for {self.username}: {results[0]}")

        # Process Maigret results
        if not isinstance(results[1], Exception):
            profiles.extend(results[1])
        else:
            print(f"Maigret error for {self.username}: {results[1]}")

        # Deduplicate by URL, preferring Maigret entries (richer metadata)
        seen_urls = {}
        for p in profiles:
            url = p['url']
            if url not in seen_urls:
                seen_urls[url] = p
            elif p['source'] == 'maigret' and seen_urls[url]['source'] == 'sherlock':
                # Prefer maigret entry because it has richer metadata
                seen_urls[url] = p

        return list(seen_urls.values())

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

        cmd = [sys.executable, "-m", SHERLOCK_MODULE, self.username, "--print-found", "--timeout", "10"]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        self.processes.append(process)

        stdout, stderr = await process.communicate()
        if stderr:
            print(f"Sherlock stderr: {stderr.decode()[:500]}")

        if self._stop_event.is_set():
            return []

        profiles = []
        if stdout:
            lines = stdout.decode().split('\n')
            for line in lines:
                if 'http' in line:
                    # Sherlock output: "[+] Platform: https://url"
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

        # Use --folderoutput to control where reports go
        reports_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'reports')
        os.makedirs(reports_dir, exist_ok=True)

        cmd = [
            sys.executable, "-m", MAIGRET_MODULE, self.username,
            "-J", "simple",
            "--timeout", "15",
            "--no-progressbar",
            "--no-autoupdate",
            "--folderoutput", reports_dir,
        ]

        if self.max_sites:
            cmd.extend(["--top-sites", str(self.max_sites)])
        else:
            cmd.extend(["--top-sites", "50"])

        if self.site_filter:
            sites = self.site_filter.split(',')
            for site in sites:
                cmd.extend(["--site", site.strip()])

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=reports_dir,  # Ensure Maigret writes reports here
        )
        self.processes.append(process)

        stdout, stderr = await process.communicate()
        if stderr:
            print(f"Maigret stderr: {stderr.decode()[:500]}")

        if self._stop_event.is_set():
            return []

        # Maigret v0.6.0 with -J simple outputs to:
        #   report_{username}_simple.json  (in folderoutput or cwd)
        # The JSON structure is: { "PlatformName": { ...details... }, ... }
        # (no username wrapper when using "simple" format)
        profiles = []
        json_path = self._find_maigret_json(reports_dir)

        if json_path:
            try:
                with open(json_path, 'r') as f:
                    data = json.load(f)

                profiles = self._parse_maigret_json(data)

            except (json.JSONDecodeError, Exception) as e:
                print(f"Failed to parse Maigret JSON: {e}")

            # Clean up the report file
            try:
                os.remove(json_path)
            except Exception:
                pass
        else:
            print(f"Maigret JSON report not found for {self.username}")
            # Try to parse from stdout as fallback
            if stdout:
                print(f"Maigret stdout: {stdout.decode()[:500]}")

        return profiles

    def _find_maigret_json(self, reports_dir: str) -> str | None:
        """Find the Maigret JSON report file, trying multiple naming patterns."""
        candidates = [
            os.path.join(reports_dir, f"report_{self.username}_simple.json"),
            os.path.join(reports_dir, f"report_{self.username}.json"),
            f"report_{self.username}_simple.json",
            f"report_{self.username}.json",
            os.path.join("reports", f"report_{self.username}_simple.json"),
            os.path.join("reports", f"report_{self.username}.json"),
        ]
        for path in candidates:
            if os.path.exists(path):
                return path
        # Glob search as last resort
        import glob
        for pattern_dir in [reports_dir, ".", "reports"]:
            matches = glob.glob(os.path.join(pattern_dir, f"*{self.username}*.json"))
            if matches:
                return matches[0]
        return None

    def _parse_maigret_json(self, data: dict) -> List[Dict[str, Any]]:
        """Parse Maigret JSON output and extract rich metadata."""
        profiles = []

        # Handle both formats:
        # Format 1 (simple): { "GitHub": {...}, "Twitter": {...} }
        # Format 2 (wrapped): { "username": { "GitHub": {...}, ... } }
        if self.username in data and isinstance(data[self.username], dict):
            # Wrapped format — unwrap
            platform_data = data[self.username]
        else:
            # Simple format — data IS the platform dict
            platform_data = data

        for platform_name, details in platform_data.items():
            if not isinstance(details, dict):
                continue

            status = details.get("status", {})
            status_text = status.get("status", "")

            # Check if profile was found (Maigret uses "Claimed" for found profiles)
            is_found = status_text == "Claimed"
            if not is_found:
                continue

            # Extract rich metadata from Maigret's `ids` field
            ids = status.get("ids", {})
            tags = status.get("tags", [])
            site_info = details.get("site", {})
            site_tags = site_info.get("tags", [])

            # Build structured metadata
            extracted_metadata = {
                "fullname": ids.get("fullname", ""),
                "bio": ids.get("bio", ids.get("description", "")),
                "image": ids.get("image", ""),
                "uid": ids.get("uid", ""),
                "created_at": ids.get("created_at", ""),
                "location": ids.get("location", ""),
                "follower_count": ids.get("follower_count", ""),
                "following_count": ids.get("following_count", ""),
                "tags": list(set(tags + site_tags)),
                # Extra fields that may exist
                "links": details.get("ids_links", []),
                "other_usernames": details.get("ids_usernames", {}),
            }

            # Add any extra IDs we find (varies per platform)
            extra_ids = {}
            skip_keys = {"fullname", "bio", "description", "image", "uid",
                         "created_at", "location", "follower_count",
                         "following_count", "username"}
            for key, value in ids.items():
                if key not in skip_keys and value:
                    extra_ids[key] = value
            extracted_metadata["extra"] = extra_ids

            # Clean empty values
            extracted_metadata = {
                k: v for k, v in extracted_metadata.items()
                if v and v != "" and v != [] and v != {}
            }

            profiles.append({
                "platform": platform_name,
                "url": details.get("url_user", ""),
                "username": self.username,
                "source": "maigret",
                "metadata": extracted_metadata,
            })

        return profiles


class ProfileScraper:
    """
    Lightweight async scraper that enriches Sherlock-only profiles
    with basic metadata by fetching public pages/APIs.
    """

    # Platforms with known public APIs or easily parseable pages
    ENRICHMENT_APIS = {
        "github": "https://api.github.com/users/{username}",
        "gitlab": "https://gitlab.com/api/v4/users?username={username}",
    }

    @staticmethod
    async def enrich_profiles(profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Try to enrich profiles that have no metadata (Sherlock results)."""
        tasks = []
        enrichable_indices = []

        for i, profile in enumerate(profiles):
            if profile.get("metadata") and len(profile["metadata"]) > 0:
                continue  # Already has metadata (from Maigret)

            platform_lower = profile["platform"].lower().replace(" ", "")
            username = profile.get("username", "")

            if platform_lower in ProfileScraper.ENRICHMENT_APIS and username:
                api_url = ProfileScraper.ENRICHMENT_APIS[platform_lower].format(
                    username=username
                )
                tasks.append(ProfileScraper._fetch_api(api_url, platform_lower))
                enrichable_indices.append(i)

        if not tasks:
            return profiles

        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for idx, result in zip(enrichable_indices, results):
                if isinstance(result, dict) and result:
                    profiles[idx]["metadata"] = result
        except Exception as e:
            print(f"Enrichment error: {e}")

        return profiles

    @staticmethod
    async def _fetch_api(url: str, platform: str) -> Dict[str, Any]:
        """Fetch a public API endpoint and extract relevant fields."""
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                headers = {"User-Agent": "CognitOS-OSINT/1.0"}
                async with session.get(url, headers=headers) as resp:
                    if resp.status != 200:
                        return {}
                    data = await resp.json()

                    if platform == "github":
                        return ProfileScraper._parse_github(data)
                    elif platform == "gitlab":
                        return ProfileScraper._parse_gitlab(data)
                    return {}
        except Exception:
            return {}

    @staticmethod
    def _parse_github(data: dict) -> Dict[str, Any]:
        meta = {}
        if data.get("name"):
            meta["fullname"] = data["name"]
        if data.get("bio"):
            meta["bio"] = data["bio"]
        if data.get("avatar_url"):
            meta["image"] = data["avatar_url"]
        if data.get("created_at"):
            meta["created_at"] = data["created_at"]
        if data.get("location"):
            meta["location"] = data["location"]
        if data.get("followers"):
            meta["follower_count"] = str(data["followers"])
        if data.get("following"):
            meta["following_count"] = str(data["following"])
        if data.get("public_repos"):
            meta["extra"] = {"public_repos_count": str(data["public_repos"])}
        if data.get("company"):
            meta.setdefault("extra", {})["company"] = data["company"]
        if data.get("blog"):
            meta.setdefault("extra", {})["blog"] = data["blog"]
        if data.get("twitter_username"):
            meta["other_usernames"] = {data["twitter_username"]: "twitter"}
        return meta

    @staticmethod
    def _parse_gitlab(data) -> Dict[str, Any]:
        if isinstance(data, list) and len(data) > 0:
            data = data[0]
        if not isinstance(data, dict):
            return {}
        meta = {}
        if data.get("name"):
            meta["fullname"] = data["name"]
        if data.get("bio"):
            meta["bio"] = data["bio"]
        if data.get("avatar_url"):
            meta["image"] = data["avatar_url"]
        if data.get("created_at"):
            meta["created_at"] = data["created_at"]
        if data.get("location"):
            meta["location"] = data["location"]
        return meta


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
    gathered = await asyncio.gather(
        *[runners[u].run_all() for u in usernames],
        return_exceptions=True,
    )

    results = {}
    for username, result in zip(usernames, gathered):
        if isinstance(result, Exception):
            print(f"Error running OSINT for {username}: {result}")
            results[username] = []
        else:
            results[username] = result

    # Enrich profiles that lack metadata (Sherlock-only results) via public APIs
    for username in results:
        try:
            results[username] = await ProfileScraper.enrich_profiles(results[username])
        except Exception as e:
            print(f"Enrichment failed for {username}: {e}")

    return results
