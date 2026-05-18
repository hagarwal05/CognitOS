"""
CognitOS Identity Nexus — Profile-Level Cross-Identity Correlation Engine

APPROACH:
  This engine does NOT compare usernames to each other. Instead, it compares
  individual PROFILES across different usernames based on extracted metadata.

  "Is agarwal05's GitHub profile the same person as hagarwal05's YouTube profile?"
  → Compare fullnames, avatars, bios, locations, creation dates, cross-links.

  Platform overlap (both usernames on the SAME platform) is treated as a
  NEGATIVE signal — the same person rarely has two accounts on one platform.

Signals (profile-level):
  1. Fullname Match — exact or fuzzy name comparison across profiles
  2. Avatar/Image Match — same profile picture URL or gravatar hash
  3. Bio/Description Similarity — shared keywords in bio text
  4. Location Match — same or similar geographic location
  5. Creation Date Proximity — accounts created around the same time
  6. Cross-Linked Usernames — Maigret-extracted linked accounts
  7. Email Hash Match — same gravatar email MD5 hash
  8. Platform Overlap Penalty — same platform = likely different people
"""

import re
import math
from typing import List, Dict, Any, Tuple, Set
from itertools import combinations


# ─── Utility Functions ───────────────────────────────────────────────────────

def normalize(s: str) -> str:
    """Lowercase and strip a string."""
    return s.strip().lower() if s else ""


def tokenize_name(name: str) -> Set[str]:
    """Split a name/bio into meaningful tokens."""
    if not name:
        return set()
    tokens = re.findall(r'[a-z]{2,}', name.lower())
    return set(tokens)


def levenshtein_similarity(s1: str, s2: str) -> float:
    """Normalized Levenshtein similarity (1.0 = identical)."""
    s1, s2 = s1.lower(), s2.lower()
    if s1 == s2:
        return 1.0
    max_len = max(len(s1), len(s2))
    if max_len == 0:
        return 0.0

    # Compute edit distance
    if len(s1) < len(s2):
        s1, s2 = s2, s1
    prev = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (c1 != c2)))
        prev = curr
    return 1.0 - (prev[-1] / max_len)


def extract_year(date_str: str) -> int | None:
    """Extract year from a date string."""
    if not date_str:
        return None
    m = re.search(r'(20\d{2})', date_str)
    return int(m.group(1)) if m else None


def extract_gravatar_hash(image_url: str) -> str | None:
    """Extract gravatar email MD5 hash from an image URL."""
    if not image_url:
        return None
    m = re.search(r'gravatar\.com/avatar/([a-f0-9]+)', image_url.lower())
    return m.group(1) if m else None


# ─── Profile Metadata Extraction ─────────────────────────────────────────────

def get_meta(profile: Dict, key: str) -> str:
    """Safely get a metadata field from a profile."""
    meta = profile.get("metadata", {})
    if not isinstance(meta, dict):
        return ""
    val = meta.get(key, "")
    return str(val).strip() if val else ""


def get_meta_list(profile: Dict, key: str) -> List[str]:
    """Safely get a list metadata field."""
    meta = profile.get("metadata", {})
    if not isinstance(meta, dict):
        return []
    val = meta.get(key, [])
    if isinstance(val, list):
        return [str(v).lower() for v in val if v]
    return []


def get_meta_dict(profile: Dict, key: str) -> Dict:
    """Safely get a dict metadata field."""
    meta = profile.get("metadata", {})
    if not isinstance(meta, dict):
        return {}
    val = meta.get(key, {})
    return val if isinstance(val, dict) else {}


def get_extra(profile: Dict, key: str) -> str:
    """Get a field from metadata.extra."""
    extra = get_meta_dict(profile, "extra")
    val = extra.get(key, "")
    return str(val).strip() if val else ""


# ─── Profile-to-Profile Comparison ───────────────────────────────────────────

def compare_two_profiles(profile_a: Dict, profile_b: Dict) -> Dict[str, Any]:
    """
    Compare two individual profiles (from different usernames) and return
    a match score with evidence. This is the core comparison unit.

    Returns a dict with score (0-1), signals breakdown, evidence list,
    and raw_data containing the actual metadata values compared.
    """
    signals = {}
    evidence = []
    boosts = []       # Strong positive signals
    penalties = []     # Negative signals
    raw_data = {}      # Actual metadata values for frontend display

    platform_a = normalize(profile_a.get("platform", ""))
    platform_b = normalize(profile_b.get("platform", ""))
    username_a = profile_a.get("username", "")
    username_b = profile_b.get("username", "")

    # ── Same platform flag (penalty applied conditionally at the end) ──
    same_platform = (platform_a == platform_b)

    # ── Signal 1: Fullname Match ──
    name_a_raw = get_meta(profile_a, "fullname")
    name_b_raw = get_meta(profile_b, "fullname")
    name_a = normalize(name_a_raw)
    name_b = normalize(name_b_raw)
    if name_a and name_b:
        raw_data["fullname"] = {"a": name_a_raw, "b": name_b_raw}
        if name_a == name_b:
            signals["fullname"] = 1.0
            boosts.append(0.9)
            evidence.append(f"Exact fullname match: '{name_a}' on {profile_a['platform']} ↔ {profile_b['platform']}")
        else:
            tokens_a = tokenize_name(name_a)
            tokens_b = tokenize_name(name_b)
            if tokens_a and tokens_b:
                shared = tokens_a & tokens_b
                total = tokens_a | tokens_b
                token_sim = len(shared) / len(total) if total else 0
                edit_sim = levenshtein_similarity(name_a, name_b)
                name_score = max(token_sim, edit_sim)
                if name_score > 0.3:
                    signals["fullname"] = round(name_score, 3)
                    if name_score >= 0.6:
                        boosts.append(name_score * 0.7)
                        evidence.append(f"Similar fullname: '{name_a}' ↔ '{name_b}' ({name_score:.0%} match)")

    # ── Signal 2: Avatar/Image Match ──
    image_a_raw = get_meta(profile_a, "image")
    image_b_raw = get_meta(profile_b, "image")
    image_a = normalize(image_a_raw)
    image_b = normalize(image_b_raw)
    if image_a and image_b:
        default_indicators = ["default", "placeholder", "noimage", "blank", "silhouette",
                              "mystery-man", "mm", "identicon", "retro", "monsterid"]
        a_is_default = any(d in image_a for d in default_indicators)
        b_is_default = any(d in image_b for d in default_indicators)

        if not a_is_default and not b_is_default:
            raw_data["avatar"] = {"a": image_a_raw, "b": image_b_raw}
            if image_a == image_b:
                signals["avatar"] = 1.0
                boosts.append(0.95)
                evidence.append(f"Same profile avatar on {profile_a['platform']} and {profile_b['platform']}")
            else:
                hash_a = extract_gravatar_hash(image_a)
                hash_b = extract_gravatar_hash(image_b)
                if hash_a and hash_b and hash_a == hash_b:
                    signals["gravatar_hash"] = 1.0
                    boosts.append(1.0)
                    raw_data["gravatar_hash"] = {"a": hash_a, "b": hash_b}
                    evidence.append(f"Same Gravatar email hash ({hash_a[:8]}...) — STRONG identity link")

    # ── Signal 3: Bio/Description Similarity ──
    bio_a_raw = get_meta(profile_a, "bio")
    bio_b_raw = get_meta(profile_b, "bio")
    bio_a = normalize(bio_a_raw)
    bio_b = normalize(bio_b_raw)
    if bio_a and bio_b and len(bio_a) > 5 and len(bio_b) > 5:
        raw_data["bio"] = {"a": bio_a_raw, "b": bio_b_raw}
        tokens_a = tokenize_name(bio_a)
        tokens_b = tokenize_name(bio_b)
        if tokens_a and tokens_b:
            shared = tokens_a & tokens_b
            stopwords = {"the", "and", "is", "in", "at", "to", "for", "of", "on", "with", "my", "am"}
            shared -= stopwords
            total = (tokens_a | tokens_b) - stopwords
            if total and shared:
                bio_score = len(shared) / len(total)
                if bio_score > 0.2:
                    signals["bio_similarity"] = round(bio_score, 3)
                    raw_data["bio"]["shared_keywords"] = sorted(list(shared)[:8])
                    evidence.append(f"Similar bio keywords: {', '.join(sorted(list(shared)[:5]))}")
                    if bio_score > 0.5:
                        boosts.append(bio_score * 0.6)

    # ── Signal 4: Location Match ──
    loc_a_raw = get_meta(profile_a, "location")
    loc_b_raw = get_meta(profile_b, "location")
    loc_a = normalize(loc_a_raw)
    loc_b = normalize(loc_b_raw)
    if loc_a and loc_b:
        raw_data["location"] = {"a": loc_a_raw, "b": loc_b_raw}
        if loc_a == loc_b:
            signals["location"] = 1.0
            boosts.append(0.6)
            evidence.append(f"Same location: '{loc_a}'")
        else:
            loc_tokens_a = set(re.findall(r'[a-z]{3,}', loc_a))
            loc_tokens_b = set(re.findall(r'[a-z]{3,}', loc_b))
            shared = loc_tokens_a & loc_tokens_b
            if shared:
                signals["location"] = 0.5
                boosts.append(0.3)
                evidence.append(f"Similar location: '{loc_a}' ↔ '{loc_b}'")

    # ── Signal 5: Creation Date Proximity ──
    date_a = get_meta(profile_a, "created_at")
    date_b = get_meta(profile_b, "created_at")
    year_a = extract_year(date_a)
    year_b = extract_year(date_b)
    if year_a and year_b:
        raw_data["created_at"] = {"a": date_a, "b": date_b}
        year_diff = abs(year_a - year_b)
        if year_diff <= 3:
            date_score = 1.0 - (year_diff / 5.0)
            signals["creation_date"] = round(date_score, 3)
            if year_diff <= 1:
                evidence.append(f"Accounts created same period (~{year_a} and ~{year_b})")

    # ── Signal 6: Cross-Linked Usernames ──
    other_names_a = set(k.lower() for k in get_meta_dict(profile_a, "other_usernames").keys())
    other_names_b = set(k.lower() for k in get_meta_dict(profile_b, "other_usernames").keys())

    if username_b.lower() in other_names_a:
        signals["cross_linked"] = 1.0
        boosts.append(0.95)
        raw_data["cross_linked"] = {"source": f"{username_a}@{profile_a['platform']}", "links_to": username_b, "all_links_a": sorted(other_names_a)}
        evidence.append(f"'{username_a}' on {profile_a['platform']} links to '{username_b}'")
    elif username_a.lower() in other_names_b:
        signals["cross_linked"] = 1.0
        boosts.append(0.95)
        raw_data["cross_linked"] = {"source": f"{username_b}@{profile_b['platform']}", "links_to": username_a, "all_links_b": sorted(other_names_b)}
        evidence.append(f"'{username_b}' on {profile_b['platform']} links to '{username_a}'")

    # Shared third-party linked usernames
    if other_names_a and other_names_b:
        shared_links = other_names_a & other_names_b
        shared_links -= {username_a.lower(), username_b.lower()}
        if shared_links:
            signals["shared_linked_accounts"] = 0.8
            boosts.append(0.7)
            raw_data["shared_linked_accounts"] = sorted(shared_links)
            evidence.append(f"Both link to same accounts: {', '.join(sorted(shared_links))}")

    # ── Signal 7: Email Hash Match ──
    email_hash_a = get_extra(profile_a, "gravatar_email_md5_hash")
    email_hash_b = get_extra(profile_b, "gravatar_email_md5_hash")
    if email_hash_a and email_hash_b and email_hash_a.lower() == email_hash_b.lower():
        signals["email_hash"] = 1.0
        boosts.append(1.0)
        raw_data["email_hash"] = {"a": email_hash_a, "b": email_hash_b}
        evidence.append(f"Same email hash ({email_hash_a[:8]}...) on {profile_a['platform']} and {profile_b['platform']}")

    # ── Signal 8: Shared Tags/Interests ──
    tags_a = set(get_meta_list(profile_a, "tags"))
    tags_b = set(get_meta_list(profile_b, "tags"))
    if tags_a and tags_b:
        shared_tags = tags_a & tags_b
        if shared_tags:
            signals["shared_tags"] = round(len(shared_tags) / len(tags_a | tags_b), 3)
            raw_data["tags"] = {"a": sorted(tags_a), "b": sorted(tags_b), "shared": sorted(shared_tags)}

    # ── Compute composite score ──
    if not boosts and not signals:
        return {
            "score": 0.0,
            "signals": signals,
            "evidence": [],
            "raw_data": {},
            "profile_a": f"{username_a}@{profile_a.get('platform', '?')}",
            "profile_b": f"{username_b}@{profile_b.get('platform', '?')}",
        }

    if boosts:
        raw_score = sum(boosts) / len(boosts)
    else:
        signal_values = [v for v in signals.values() if v > 0]
        raw_score = (sum(signal_values) / len(signal_values)) * 0.3 if signal_values else 0.0

    # ── Apply same-platform penalty CONDITIONALLY ──
    has_strong_identity = any(k in signals for k in [
        "gravatar_hash", "cross_linked", "email_hash", "avatar",
        "shared_linked_accounts",
    ])
    if same_platform:
        if has_strong_identity:
            penalty = 0.0
            signals["same_platform_note"] = "overridden by strong identity signal"
        elif signals.get("fullname", 0) >= 0.8:
            penalty = 0.15
            signals["same_platform_penalty"] = -0.15
        else:
            penalty = 0.5
            signals["same_platform_penalty"] = -0.5
    else:
        penalty = 0.0

    final_score = max(0.0, min(1.0, raw_score - penalty))

    return {
        "score": round(final_score, 3),
        "signals": signals,
        "evidence": evidence,
        "raw_data": raw_data,
        "profile_a": f"{username_a}@{profile_a.get('platform', '?')}",
        "profile_b": f"{username_b}@{profile_b.get('platform', '?')}",
    }


# ─── Cross-Username Profile Matching ─────────────────────────────────────────

def find_profile_matches(
    profiles_a: List[Dict], profiles_b: List[Dict]
) -> List[Dict[str, Any]]:
    """
    Compare every profile from username A against every profile from username B.
    Deduplicates by keeping only the best match per unique platform pair.
    Returns the strongest DIVERSE matches sorted by score.
    """
    all_matches = []

    for pa in profiles_a:
        for pb in profiles_b:
            result = compare_two_profiles(pa, pb)
            if result["score"] > 0.05:  # Only keep non-trivial matches
                all_matches.append(result)

    all_matches.sort(key=lambda x: x["score"], reverse=True)

    # Deduplicate: collapse matches that have identical evidence.
    # A cross-link from jdoe_dev's GitHub to johndoe123 will fire for EVERY
    # johndoe123 profile — we only keep the strongest one.
    # Also keep at most one match per unique (source_platform, target_platform) pair.
    seen_evidence = set()
    seen_source = set()
    deduped = []
    for m in all_matches:
        # Evidence fingerprint — if we've already seen this exact evidence set, skip
        evidence_key = frozenset(m.get("evidence", []))
        signal_keys = frozenset(m.get("signals", {}).keys())
        dedup_key = (evidence_key, signal_keys)

        if dedup_key in seen_evidence:
            continue

        # Also limit: max one match per source profile (e.g., jdoe_dev@GitHub)
        # to prevent the same profile flooding results
        source_b = m.get("profile_b", "")
        if evidence_key and source_b in seen_source:
            continue

        deduped.append(m)
        seen_evidence.add(dedup_key)
        if evidence_key:
            seen_source.add(source_b)

    return deduped


def aggregate_match_score(matches: List[Dict]) -> Dict[str, Any]:
    """
    Aggregate individual profile-pair matches into an overall
    identity correlation score between two usernames.

    Picks the top N DIVERSE matches (different platform pairs, different evidence)
    to provide a rich, non-repetitive evidence summary.
    """
    if not matches:
        return {
            "composite_score": 0.0,
            "top_matches": [],
            "evidence": [],
            "match_summary": "No meaningful profile-level matches found.",
        }

    # Take top 8 for scoring, but show top 5 in UI
    top_matches = matches[:8]
    strong_matches = [m for m in top_matches if m["score"] >= 0.3]
    all_scored = strong_matches if strong_matches else top_matches

    if strong_matches:
        # Weight: strongest match 50%, rest averaged 50%
        scores = [m["score"] for m in strong_matches]
        if len(scores) == 1:
            composite = scores[0]
        else:
            composite = scores[0] * 0.5 + (sum(scores[1:]) / len(scores[1:])) * 0.5
    else:
        scores = [m["score"] for m in top_matches]
        composite = sum(scores) / len(scores) * 0.4

    # Collect UNIQUE evidence from all matches (not just top 5)
    all_evidence = []
    seen = set()
    for m in matches:
        for e in m.get("evidence", []):
            if e not in seen:
                seen.add(e)
                all_evidence.append(e)

    return {
        "composite_score": round(min(composite, 1.0), 3),
        "top_matches": matches[:5],  # Top 5 diverse matches for UI
        "evidence": all_evidence[:12],
        "match_summary": f"{len(strong_matches)} strong profile-level match(es) found across {len(matches)} comparisons.",
        "num_strong": len(strong_matches),
        "num_total": len(matches),
    }


# ─── Platform Overlap Analysis ───────────────────────────────────────────────

def compute_platform_overlap_penalty(
    profiles_a: List[Dict], profiles_b: List[Dict]
) -> Dict[str, Any]:
    """
    Platform overlap is a NEGATIVE signal.
    If both usernames have accounts on the same platform, it suggests
    they are different people (same person wouldn't need two accounts).

    Exception: Some platforms allow multiple accounts (Reddit, Discord).
    """
    multi_account_platforms = {
        "reddit", "discord", "telegram", "email", "mastodon",
        "fediverse", "matrix", "keybase", "protonmail",
    }

    platforms_a = set()
    platforms_b = set()
    for p in profiles_a:
        platforms_a.add(normalize(p.get("platform", "")))
    for p in profiles_b:
        platforms_b.add(normalize(p.get("platform", "")))

    shared = platforms_a & platforms_b
    meaningful_overlap = shared - multi_account_platforms

    evidence = []
    penalty = 0.0

    if meaningful_overlap:
        # Each overlapping platform is mild evidence against same-person
        penalty = min(len(meaningful_overlap) * 0.03, 0.15)
        if len(meaningful_overlap) >= 3:
            evidence.append(
                f"Both usernames have accounts on {len(meaningful_overlap)} "
                f"shared platforms ({', '.join(sorted(list(meaningful_overlap)[:5]))})"
                f" — suggests potentially different people"
            )

    return {
        "penalty": round(penalty, 3),
        "overlapping_platforms": sorted(meaningful_overlap),
        "evidence": evidence,
    }


# ─── Main Correlation Pipeline ──────────────────────────────────────────────

def correlate_identities(
    profiles_by_username: Dict[str, List[Dict[str, Any]]]
) -> Dict[str, Any]:
    """
    Main entry point: compares profiles across usernames at the PROFILE level.
    Returns pairwise analysis and identity clusters.
    """
    usernames = list(profiles_by_username.keys())

    if len(usernames) < 2:
        return {
            "pairs": [],
            "clusters": [{
                "members": usernames,
                "confidence": 1.0,
                "evidence": ["Single username — no cross-correlation possible."],
            }],
            "summary": "Only one username provided.",
        }

    # ─── Pairwise Profile-Level Analysis ─────────────────────────────────
    pairs = []
    for u1, u2 in combinations(usernames, 2):
        p1 = profiles_by_username[u1]
        p2 = profiles_by_username[u2]

        # Find all profile-level matches
        profile_matches = find_profile_matches(p1, p2)

        # Aggregate into an overall score
        aggregated = aggregate_match_score(profile_matches)

        # Apply platform overlap penalty
        overlap = compute_platform_overlap_penalty(p1, p2)
        adjusted_score = max(0.0, aggregated["composite_score"] - overlap["penalty"])

        # Combine evidence
        all_evidence = aggregated["evidence"] + overlap["evidence"]

        # Build detailed signals for the evidence panel
        signal_breakdown = {
            "profile_matches": {
                "score": aggregated["composite_score"],
                "num_strong": aggregated.get("num_strong", 0),
                "num_total": aggregated.get("num_total", 0),
                "top_matches": aggregated["top_matches"],
            },
            "platform_overlap": {
                "score": -overlap["penalty"],
                "overlapping": overlap["overlapping_platforms"],
            },
        }

        pairs.append({
            "username_a": u1,
            "username_b": u2,
            "composite_score": round(adjusted_score, 3),
            "signals": signal_breakdown,
            "evidence": all_evidence,
        })

    pairs.sort(key=lambda x: x["composite_score"], reverse=True)

    # ─── Clustering via Union-Find ───────────────────────────────────────
    CLUSTER_THRESHOLD = 0.25  # Lower since profile-level matches are strict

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
        member_pairs = [
            p for p in pairs
            if p["username_a"] in members and p["username_b"] in members
        ]
        if member_pairs:
            avg_score = sum(p["composite_score"] for p in member_pairs) / len(member_pairs)
            cluster_evidence = []
            for p in member_pairs:
                cluster_evidence.extend(p["evidence"])
            cluster_evidence = list(dict.fromkeys(cluster_evidence))
        else:
            avg_score = 0.0
            cluster_evidence = ["No cross-correlation data — isolated identity."]

        clusters.append({
            "members": sorted(members),
            "confidence": round(avg_score, 3),
            "evidence": cluster_evidence[:10],
        })

    clusters.sort(key=lambda c: (len(c["members"]), c["confidence"]), reverse=True)

    total_profiles = sum(len(v) for v in profiles_by_username.values())
    return {
        "pairs": pairs,
        "clusters": clusters,
        "summary": f"Analyzed {len(usernames)} usernames across {total_profiles} profiles at the profile level. Found {len(clusters)} identity cluster(s).",
    }
