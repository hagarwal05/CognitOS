"""
CognitOS Identity Nexus — Multi-Provider LLM Correlation

Supports any OpenAI-compatible API endpoint:
  - Gemini (via Google's OpenAI-compatible endpoint)
  - OpenRouter (free models available)
  - Groq (fast, free tier)
  - Any other OpenAI-compatible provider

Uses raw HTTP requests — no provider-specific SDKs needed.
"""

import json
import time
import requests
from typing import List, Dict, Any


# ─── Provider Configurations ─────────────────────────────────────────────────

PROVIDERS = {
    "gemini": {
        "name": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "default_model": "gemini-2.0-flash-lite",
        "auth_header": "Bearer",
    },
    "openrouter": {
        "name": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "meta-llama/llama-4-maverick:free",
        "auth_header": "Bearer",
    },
    "groq": {
        "name": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "llama-3.3-70b-versatile",
        "auth_header": "Bearer",
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "auth_header": "Bearer",
    },
    "custom": {
        "name": "Custom OpenAI-Compatible",
        "base_url": "",  # User provides
        "default_model": "",  # User provides
        "auth_header": "Bearer",
    },
}


def _call_openai_compatible(
    base_url: str,
    api_key: str,
    model: str,
    prompt: str,
    max_retries: int = 2,
) -> str:
    """
    Call any OpenAI-compatible chat completions endpoint.
    Handles rate limiting with retry + backoff.
    """
    url = f"{base_url.rstrip('/')}/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    # OpenRouter requires extra headers
    if "openrouter" in base_url:
        headers["HTTP-Referer"] = "https://cognitos-osint.app"
        headers["X-Title"] = "CognitOS Identity Nexus"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are an elite OSINT analyst. Respond only with valid JSON."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 2000,
    }

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)

            if resp.status_code == 200:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return content.strip()

            elif resp.status_code == 429:
                # Rate limited — wait and retry
                wait_time = min(2 ** attempt * 5, 30)
                # Try to extract retry-after from response
                try:
                    error_data = resp.json()
                    error_msg = str(error_data.get("error", {}).get("message", ""))
                    if "retry" in error_msg.lower():
                        import re
                        match = re.search(r'(\d+\.?\d*)\s*s', error_msg)
                        if match:
                            wait_time = min(float(match.group(1)) + 1, 35)
                except Exception:
                    pass

                if attempt < max_retries:
                    print(f"Rate limited. Waiting {wait_time:.0f}s before retry {attempt + 1}...")
                    time.sleep(wait_time)
                    continue
                else:
                    last_error = f"Rate limited after {max_retries + 1} attempts. Try again later or use a different provider."

            else:
                error_msg = resp.text[:300]
                try:
                    error_data = resp.json()
                    error_msg = error_data.get("error", {}).get("message", resp.text[:300])
                except Exception:
                    pass
                last_error = f"API error {resp.status_code}: {error_msg}"

        except requests.exceptions.Timeout:
            last_error = "Request timed out after 60s"
        except requests.exceptions.ConnectionError:
            last_error = f"Could not connect to {base_url}"
        except Exception as e:
            last_error = str(e)

        if attempt < max_retries:
            time.sleep(2 ** attempt)

    raise Exception(last_error or "Unknown LLM error")


def correlate_profiles_llm(
    profiles_by_username: Dict[str, List[Dict[str, Any]]],
    algorithmic_analysis: Dict[str, Any],
    api_key: str,
    provider: str = "gemini",
    custom_model: str = "",
    custom_base_url: str = "",
) -> Dict[str, Any]:
    """
    LLM-enhanced correlation: feeds ALL profiles with ALL metadata
    so the LLM can identify which specific profiles belong to the same person.
    """
    if not api_key:
        return {
            "llm_available": False,
            "clusters": algorithmic_analysis.get("clusters", []),
            "narrative": "No API key provided. Showing algorithmic analysis only.",
            "enhanced_pairs": [],
        }

    # Resolve provider config
    provider_config = PROVIDERS.get(provider, PROVIDERS["gemini"])
    base_url = custom_base_url or provider_config["base_url"]
    model = custom_model or provider_config["default_model"]

    if not base_url:
        return {
            "llm_available": False,
            "clusters": algorithmic_analysis.get("clusters", []),
            "narrative": "No API base URL configured for this provider.",
            "enhanced_pairs": [],
        }

    try:
        # Build FULL profile data for the LLM — every profile with all metadata
        all_profiles = {}
        for username, profiles in profiles_by_username.items():
            profile_list = []
            for p in profiles:
                entry = {
                    "platform": p.get("platform", ""),
                    "url": p.get("url", ""),
                    "source": p.get("source", ""),
                }
                # Include ALL available metadata
                meta = p.get("metadata", {})
                if isinstance(meta, dict) and meta:
                    for key in ["fullname", "bio", "image", "location", "created_at",
                                "follower_count", "following_count", "uid"]:
                        if meta.get(key):
                            entry[key] = meta[key]
                    if meta.get("tags"):
                        entry["tags"] = meta["tags"]
                    if meta.get("other_usernames"):
                        entry["linked_usernames"] = meta["other_usernames"]
                    if meta.get("extra"):
                        extra = meta["extra"]
                        if isinstance(extra, dict):
                            for ek, ev in extra.items():
                                if ev:
                                    entry[f"extra_{ek}"] = ev
                profile_list.append(entry)
            all_profiles[username] = profile_list

        # Also include the algorithmic evidence for context
        algo_evidence = []
        for pair in algorithmic_analysis.get("pairs", []):
            algo_evidence.append({
                "username_a": pair["username_a"],
                "username_b": pair["username_b"],
                "algorithmic_score": pair["composite_score"],
                "evidence": pair["evidence"][:8],
            })

        prompt = f"""You are an elite OSINT analyst. You have been given profiles discovered across hundreds of platforms for multiple usernames.

YOUR TASK: Analyze the individual profiles and their metadata to determine which specific profiles (potentially from DIFFERENT usernames) belong to the SAME real person.

DO NOT just compare usernames lexically. Instead, look at each profile's:
- Fullname (is "John Doe" on GitHub the same as "J. Doe" on Dev.to?)
- Profile photo/avatar URLs (same image = strong link)
- Bio/description text (shared keywords, similar language)
- Location (same city/country)
- Account creation dates (created around same time)
- Linked usernames (one profile explicitly links to another username)
- Gravatar email hashes (same hash = same email = same person)
- Follower patterns, UID similarity, tags

IMPORTANT: Two usernames on the SAME platform is WEAK evidence they're the same person — people rarely have duplicate accounts on one platform.

## All Discovered Profiles (with metadata)
{json.dumps(all_profiles, indent=2)}

## Algorithmic Pre-Analysis
{json.dumps(algo_evidence, indent=2)}

Produce a JSON response with these exact keys:

{{
  "narrative": "A 2-3 paragraph intelligence summary. Be SPECIFIC: cite which exact profiles on which platforms matched and WHY (e.g., 'The GitHub profile for agarwal05 lists fullname John Agarwal which matches the hagarwal05 WordPress profile listing the same name and gravatar hash'). Explain which profiles are linked and which are isolated.",
  
  "clusters": [
    {{
      "members": ["username1", "username2"],
      "confidence": 0.85,
      "label": "Descriptive cluster label",
      "reasoning": "Specific evidence: cite platforms, metadata fields that matched.",
      "matching_profiles": ["username1@GitHub ↔ username2@Dev.to (same fullname)", "username1@WordPress ↔ username2@WordPress (same gravatar hash)"]
    }}
  ],
  
  "enhanced_pairs": [
    {{
      "username_a": "user1",
      "username_b": "user2",
      "llm_confidence": 0.82,
      "key_insight": "Specific evidence for this pair — cite exact profiles and metadata matches."
    }}
  ]
}}

Rules:
- confidence values are floats 0.0 to 1.0
- Be forensically precise — cite specific platform names and metadata fields
- If two usernames share NO metadata similarities, say so clearly
- Return ONLY valid JSON, no markdown or code fences"""

        response_text = _call_openai_compatible(
            base_url=base_url,
            api_key=api_key,
            model=model,
            prompt=prompt,
            max_retries=2,
        )

        # Clean markdown formatting
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()

        result = json.loads(response_text)

        return {
            "llm_available": True,
            "provider": f"{provider_config['name']} ({model})",
            "narrative": result.get("narrative", "LLM analysis completed."),
            "clusters": result.get("clusters", algorithmic_analysis.get("clusters", [])),
            "enhanced_pairs": result.get("enhanced_pairs", []),
        }

    except json.JSONDecodeError:
        return {
            "llm_available": True,
            "provider": f"{provider_config['name']} ({model})",
            "narrative": response_text if 'response_text' in dir() else "LLM response could not be parsed as JSON.",
            "clusters": algorithmic_analysis.get("clusters", []),
            "enhanced_pairs": [],
        }
    except Exception as e:
        return {
            "llm_available": False,
            "narrative": f"LLM analysis failed: {str(e)}. Showing algorithmic results only.",
            "clusters": algorithmic_analysis.get("clusters", []),
            "enhanced_pairs": [],
        }



