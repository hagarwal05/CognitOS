"""
CognitOS Identity Nexus — Cross-Identity Correlation Engine

This is the novel algorithmic core that differentiates CognitOS from existing
OSINT tools. It takes profiles discovered for MULTIPLE usernames and computes
correlation scores to identify which usernames likely belong to the same person.

Signals used:
  1. Username Similarity — edit distance, shared tokens, common patterns
  2. Platform Overlap — same platforms across different usernames
  3. Behavioral Fingerprint — platform category vectors (dev, gaming, social, etc.)
  4. Metadata Cross-Reference — bio text, timestamps, tags from Maigret
"""

import re
import math
from typing import List, Dict, Any, Tuple
from itertools import combinations


# ─── Platform Category Taxonomy ──────────────────────────────────────────────
# Classifies platforms into behavioral categories for fingerprint comparison

PLATFORM_CATEGORIES = {
    # Developer / Tech
    "github": "developer", "gitlab": "developer", "gitea": "developer",
    "gitee": "developer", "docker hub": "developer", "docker": "developer",
    "stackoverflow": "developer", "stack overflow": "developer",
    "hackerrank": "developer", "hackerearth": "developer",
    "codechef": "developer", "codeforces": "developer", "codewars": "developer",
    "codecademy": "developer", "replit": "developer", "replit.com": "developer",
    "dev.to": "developer", "dev": "developer", "hackmd": "developer",
    "rubygems": "developer", "npm": "developer", "pypi": "developer",
    "laracasts": "developer", "cplusplus": "developer",
    "geeksforgeeks": "developer", "huggingface": "developer",
    "hugging face": "developer", "kaggle": "developer",

    # Gaming
    "steam": "gaming", "steamcommunity": "gaming",
    "xbox gamertag": "gaming", "xbox": "gaming",
    "playstation": "gaming", "psn": "gaming",
    "chess": "gaming", "chess.com": "gaming", "lichess": "gaming",
    "pokemonshowdown": "gaming", "pokemon showdown": "gaming",
    "runescape": "gaming", "minecraft": "gaming", "mojang": "gaming",
    "kongregate": "gaming", "itch.io": "gaming", "itch": "gaming",
    "osu": "gaming", "osu!": "gaming", "tetr.io": "gaming", "tetrio": "gaming",
    "boardgamegeek": "gaming", "nintendolife": "gaming", "nitrotype": "gaming",
    "monkeytype": "gaming", "typeracer": "gaming", "trovo": "gaming",
    "kick": "gaming", "wowhead": "gaming",

    # Social Media
    "twitter": "social", "x": "social",
    "facebook": "social", "instagram": "social",
    "tiktok": "social", "snapchat": "social",
    "bluesky": "social", "bsky": "social",
    "mastodon": "social", "fosstodon": "social",
    "threads": "social", "clubhouse": "social",
    "vk": "social", "telegram": "social", "t.me": "social",
    "discord": "social", "reddit": "social",
    "tumblr": "social", "plurk": "social",

    # Creative / Art
    "behance": "creative", "dribbble": "creative",
    "deviantart": "creative", "artstation": "creative",
    "cgtrader": "creative", "sketchfab": "creative",
    "myminifactory": "creative", "redbubble": "creative",
    "soundcloud": "creative", "audiojungle": "creative",
    "reverbnation": "creative", "freesound": "creative",
    "furaffinity": "creative", "colourlovers": "creative",
    "wattpad": "creative", "archiveofourown": "creative",

    # Video / Streaming
    "youtube": "video", "twitch": "video",
    "dailymotion": "video", "rumble": "video",
    "vimeo": "video", "clapperapp": "video",

    # Professional / Business
    "linkedin": "professional", "freelancer": "professional",
    "topmate": "professional", "kwork": "professional",
    "about.me": "professional", "slides": "professional",
    "speakerdeck": "professional", "academia.edu": "professional",
    "academia": "professional", "researchgate": "professional",

    # Financial
    "cashapp": "financial", "cash app": "financial",
    "venmo": "financial", "paypal": "financial",
    "buymeacoffee": "financial", "buymeacoff.ee": "financial",
    "ko-fi": "financial", "patreon": "financial",

    # Content / Blogging
    "medium": "blogging", "substack": "blogging",
    "wordpress": "blogging", "hubpages": "blogging",
    "blogger": "blogging", "hackernews": "blogging",
    "hacker news": "blogging", "disqus": "blogging",
    "issuu": "blogging",

    # Link Aggregator
    "linktree": "aggregator", "linktr.ee": "aggregator",
    "allmylinks": "aggregator", "carrd": "aggregator",

    # Misc / Lifestyle
    "pinterest": "lifestyle", "goodreads": "lifestyle",
    "duolingo": "lifestyle", "memrise": "lifestyle",
    "strava": "lifestyle", "untappd": "lifestyle",
    "geocaching": "lifestyle", "flightradar24": "lifestyle",
    "couchsurfing": "lifestyle", "polarsteps": "lifestyle",
    "houzz": "lifestyle", "trakt": "lifestyle",
}

ALL_CATEGORIES = sorted(set(PLATFORM_CATEGORIES.values()))


# ─── Utility Functions ───────────────────────────────────────────────────────

def levenshtein_distance(s1: str, s2: str) -> int:
    """Compute the Levenshtein (edit) distance between two strings."""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)

    prev_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        curr_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = prev_row[j + 1] + 1
            deletions = curr_row[j] + 1
            substitutions = prev_row[j] + (c1 != c2)
            curr_row.append(min(insertions, deletions, substitutions))
        prev_row = curr_row

    return prev_row[-1]


def normalize_platform_name(name: str) -> str:
    """Normalize platform name for consistent matching."""
    return re.sub(r'[^a-z0-9.]', '', name.lower().strip())


def tokenize_username(username: str) -> List[str]:
    """Split a username into meaningful tokens."""
    # Split on common delimiters: _, -, ., digits<->letters boundaries
    tokens = re.split(r'[_\-.\s]+', username.lower())
    # Also split camelCase and digit boundaries
    expanded = []
    for token in tokens:
        parts = re.findall(r'[a-z]+|[0-9]+', token)
        expanded.extend(parts)
    return [t for t in expanded if len(t) > 1]  # filter single chars


def longest_common_substring(s1: str, s2: str) -> str:
    """Find the longest common substring between two strings."""
    m, n = len(s1), len(s2)
    result = ""
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
                if dp[i][j] > len(result):
                    result = s1[i - dp[i][j]:i]
            else:
                dp[i][j] = 0
    return result


def cosine_similarity(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    """Compute cosine similarity between two sparse vectors."""
    all_keys = set(vec_a.keys()) | set(vec_b.keys())
    dot = sum(vec_a.get(k, 0) * vec_b.get(k, 0) for k in all_keys)
    mag_a = math.sqrt(sum(v ** 2 for v in vec_a.values()))
    mag_b = math.sqrt(sum(v ** 2 for v in vec_b.values()))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def classify_platform(platform_name: str) -> str:
    """Classify a platform name into a behavioral category."""
    normalized = normalize_platform_name(platform_name)
    # Try exact match first
    if normalized in PLATFORM_CATEGORIES:
        return PLATFORM_CATEGORIES[normalized]
    # Try substring match
    for key, category in PLATFORM_CATEGORIES.items():
        if key in normalized or normalized in key:
            return category
    return "other"


# ─── Correlation Signal Functions ────────────────────────────────────────────

def compute_username_similarity(u1: str, u2: str) -> Dict[str, Any]:
    """
    Signal 1: Username Similarity Analysis
    Measures how similar two usernames are lexically.
    """
    u1_lower = u1.lower()
    u2_lower = u2.lower()

    # Edit distance normalized to [0, 1]
    max_len = max(len(u1_lower), len(u2_lower))
    edit_dist = levenshtein_distance(u1_lower, u2_lower)
    edit_similarity = 1.0 - (edit_dist / max_len) if max_len > 0 else 0.0

    # Shared tokens
    tokens_1 = set(tokenize_username(u1))
    tokens_2 = set(tokenize_username(u2))
    shared_tokens = tokens_1 & tokens_2
    all_tokens = tokens_1 | tokens_2
    token_overlap = len(shared_tokens) / len(all_tokens) if all_tokens else 0.0

    # Longest common substring
    lcs = longest_common_substring(u1_lower, u2_lower)
    lcs_ratio = len(lcs) / max_len if max_len > 0 else 0.0

    # Composite score (weighted)
    score = (
        0.3 * edit_similarity +
        0.4 * token_overlap +
        0.3 * lcs_ratio
    )

    evidence = []
    if shared_tokens:
        evidence.append(f"Shared name tokens: {', '.join(sorted(shared_tokens))}")
    if len(lcs) >= 3:
        evidence.append(f"Longest common substring: '{lcs}' ({len(lcs)} chars)")
    if edit_similarity > 0.5:
        evidence.append(f"High lexical similarity ({edit_similarity:.0%})")

    return {
        "score": round(min(score, 1.0), 3),
        "edit_similarity": round(edit_similarity, 3),
        "token_overlap": round(token_overlap, 3),
        "lcs": lcs,
        "shared_tokens": list(shared_tokens),
        "evidence": evidence,
    }


def compute_platform_overlap(
    profiles_1: List[Dict], profiles_2: List[Dict]
) -> Dict[str, Any]:
    """
    Signal 2: Platform Overlap
    Checks if both usernames have profiles on the same platforms.
    Having accounts on the same niche platforms is more significant.
    """
    platforms_1 = {normalize_platform_name(p["platform"]) for p in profiles_1}
    platforms_2 = {normalize_platform_name(p["platform"]) for p in profiles_2}

    shared = platforms_1 & platforms_2
    total = platforms_1 | platforms_2

    # Jaccard similarity
    overlap_ratio = len(shared) / len(total) if total else 0.0

    # Weight niche platforms higher — large mainstream platforms are less meaningful
    mainstream = {"instagram", "twitter", "facebook", "tiktok", "youtube",
                  "snapchat", "linkedin", "reddit", "discord", "pinterest",
                  "telegram", "twitch"}
    niche_shared = shared - mainstream
    niche_weight = min(len(niche_shared) * 0.1, 0.3)  # bonus up to 0.3

    score = min(overlap_ratio + niche_weight, 1.0)

    evidence = []
    if shared:
        evidence.append(f"Both found on {len(shared)} shared platforms")
    if niche_shared:
        evidence.append(f"Shared niche platforms: {', '.join(sorted(niche_shared))}")

    return {
        "score": round(score, 3),
        "shared_platforms": sorted(shared),
        "niche_shared": sorted(niche_shared),
        "overlap_ratio": round(overlap_ratio, 3),
        "evidence": evidence,
    }


def compute_behavioral_fingerprint(
    profiles_1: List[Dict], profiles_2: List[Dict]
) -> Dict[str, Any]:
    """
    Signal 3: Behavioral Fingerprint via Platform Category Vectors
    Creates a vector of platform categories for each username and computes
    cosine similarity. If two usernames have a similar "interest profile"
    (e.g., both heavy on developer + gaming platforms), that's a correlation signal.
    """
    def build_category_vector(profiles: List[Dict]) -> Dict[str, float]:
        vec = {}
        for p in profiles:
            cat = classify_platform(p["platform"])
            vec[cat] = vec.get(cat, 0) + 1.0
        # Normalize
        total = sum(vec.values())
        if total > 0:
            vec = {k: v / total for k, v in vec.items()}
        return vec

    vec_1 = build_category_vector(profiles_1)
    vec_2 = build_category_vector(profiles_2)

    sim = cosine_similarity(vec_1, vec_2)

    # Find dominant shared categories
    shared_categories = []
    for cat in ALL_CATEGORIES:
        if vec_1.get(cat, 0) > 0.1 and vec_2.get(cat, 0) > 0.1:
            shared_categories.append(cat)

    evidence = []
    if sim > 0.5:
        evidence.append(f"Similar online behavioral fingerprint (cosine similarity: {sim:.2f})")
    if shared_categories:
        evidence.append(f"Both active in: {', '.join(shared_categories)}")

    return {
        "score": round(sim, 3),
        "vector_1": {k: round(v, 3) for k, v in vec_1.items()},
        "vector_2": {k: round(v, 3) for k, v in vec_2.items()},
        "shared_categories": shared_categories,
        "evidence": evidence,
    }


def compute_metadata_crossref(
    profiles_1: List[Dict], profiles_2: List[Dict]
) -> Dict[str, Any]:
    """
    Signal 4: Metadata Cross-Reference
    When Maigret provides rich metadata (tags, bio, etc.), compare across users.
    """
    def extract_tags(profiles: List[Dict]) -> set:
        tags = set()
        for p in profiles:
            meta = p.get("metadata", {})
            if isinstance(meta, dict):
                for key in ["tags", "categories", "interests"]:
                    val = meta.get(key)
                    if isinstance(val, list):
                        tags.update(str(t).lower() for t in val)
                    elif isinstance(val, str):
                        tags.add(val.lower())
                # Also extract from status
                status = meta.get("status", {})
                if isinstance(status, dict):
                    tags_list = status.get("tags", [])
                    if isinstance(tags_list, list):
                        tags.update(str(t).lower() for t in tags_list)
        return tags

    tags_1 = extract_tags(profiles_1)
    tags_2 = extract_tags(profiles_2)

    shared_tags = tags_1 & tags_2
    all_tags = tags_1 | tags_2

    score = len(shared_tags) / len(all_tags) if all_tags else 0.0

    evidence = []
    if shared_tags:
        evidence.append(f"Shared metadata tags: {', '.join(sorted(shared_tags))}")

    return {
        "score": round(min(score, 1.0), 3),
        "shared_tags": sorted(shared_tags),
        "evidence": evidence,
    }


# ─── Main Correlation Pipeline ──────────────────────────────────────────────

def correlate_identities(
    profiles_by_username: Dict[str, List[Dict[str, Any]]]
) -> Dict[str, Any]:
    """
    Main entry point: takes a dict of {username: [profiles]} and returns
    pairwise correlation analysis and identity clusters.
    """
    usernames = list(profiles_by_username.keys())

    if len(usernames) < 2:
        return {
            "pairs": [],
            "clusters": [{"members": usernames, "confidence": 1.0, "evidence": ["Single username — no cross-correlation possible."]}],
            "summary": "Only one username provided. Cross-identity correlation requires multiple usernames.",
        }

    # ─── Pairwise Analysis ───────────────────────────────────────────────
    pairs = []
    for u1, u2 in combinations(usernames, 2):
        p1 = profiles_by_username[u1]
        p2 = profiles_by_username[u2]

        username_sim = compute_username_similarity(u1, u2)
        platform_overlap = compute_platform_overlap(p1, p2)
        behavioral = compute_behavioral_fingerprint(p1, p2)
        metadata = compute_metadata_crossref(p1, p2)

        # Weighted composite score
        composite = (
            0.25 * username_sim["score"] +
            0.25 * platform_overlap["score"] +
            0.30 * behavioral["score"] +
            0.20 * metadata["score"]
        )

        # Collect all evidence
        all_evidence = (
            username_sim["evidence"] +
            platform_overlap["evidence"] +
            behavioral["evidence"] +
            metadata["evidence"]
        )

        pairs.append({
            "username_a": u1,
            "username_b": u2,
            "composite_score": round(composite, 3),
            "signals": {
                "username_similarity": username_sim,
                "platform_overlap": platform_overlap,
                "behavioral_fingerprint": behavioral,
                "metadata_crossref": metadata,
            },
            "evidence": all_evidence,
        })

    # Sort pairs by composite score descending
    pairs.sort(key=lambda x: x["composite_score"], reverse=True)

    # ─── Clustering via Union-Find ───────────────────────────────────────
    # Link usernames whose composite score exceeds a threshold
    CLUSTER_THRESHOLD = 0.35

    parent = {u: u for u in usernames}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        px, py = find(x), find(y)
        if px != py:
            parent[px] = py

    for pair in pairs:
        if pair["composite_score"] >= CLUSTER_THRESHOLD:
            union(pair["username_a"], pair["username_b"])

    # Build clusters
    cluster_map: Dict[str, List[str]] = {}
    for u in usernames:
        root = find(u)
        cluster_map.setdefault(root, []).append(u)

    clusters = []
    for members in cluster_map.values():
        # Cluster confidence = average of pairwise scores within cluster
        member_pairs = [
            p for p in pairs
            if p["username_a"] in members and p["username_b"] in members
        ]
        if member_pairs:
            avg_score = sum(p["composite_score"] for p in member_pairs) / len(member_pairs)
            cluster_evidence = []
            for p in member_pairs:
                cluster_evidence.extend(p["evidence"])
            # Deduplicate evidence
            cluster_evidence = list(dict.fromkeys(cluster_evidence))
        else:
            avg_score = 0.0
            cluster_evidence = ["No cross-correlation data — isolated identity."]

        clusters.append({
            "members": sorted(members),
            "confidence": round(avg_score, 3),
            "evidence": cluster_evidence[:10],  # Top 10 evidence items
        })

    # Sort clusters by size desc, then confidence desc
    clusters.sort(key=lambda c: (len(c["members"]), c["confidence"]), reverse=True)

    return {
        "pairs": pairs,
        "clusters": clusters,
        "summary": f"Analyzed {len(usernames)} usernames across {sum(len(v) for v in profiles_by_username.values())} profiles. Found {len(clusters)} identity cluster(s).",
    }
