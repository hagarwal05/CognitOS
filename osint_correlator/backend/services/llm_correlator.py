"""
CognitOS Identity Nexus — LLM-Enhanced Correlation

Takes the algorithmic pre-analysis from correlation_engine.py and uses
Google Gemini to produce human-readable intelligence summaries with
refined confidence scores and narrative reasoning.
"""

import json
import google.generativeai as genai
from typing import List, Dict, Any


def correlate_profiles_llm(
    profiles_by_username: Dict[str, List[Dict[str, Any]]],
    algorithmic_analysis: Dict[str, Any],
    api_key: str,
) -> Dict[str, Any]:
    """
    Enhanced LLM correlation for multi-username cross-identity analysis.
    
    Takes:
      - profiles_by_username: {username: [profile_dicts]}
      - algorithmic_analysis: output from correlation_engine.correlate_identities()
      - api_key: Google Gemini API key
    
    Returns enhanced analysis with LLM-generated reasoning.
    """
    if not api_key:
        return {
            "llm_available": False,
            "clusters": algorithmic_analysis.get("clusters", []),
            "narrative": "No API key provided. Showing algorithmic analysis only.",
            "enhanced_pairs": [],
        }

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash')

        # Build a concise summary for the LLM (avoid sending huge payloads)
        username_summaries = {}
        for username, profiles in profiles_by_username.items():
            platforms = [p["platform"] for p in profiles]
            username_summaries[username] = {
                "total_profiles": len(profiles),
                "platforms": platforms[:30],  # Cap at 30 for token efficiency
                "sources": list(set(p["source"] for p in profiles)),
            }

        # Simplify pair data for the LLM
        pair_summaries = []
        for pair in algorithmic_analysis.get("pairs", []):
            pair_summaries.append({
                "username_a": pair["username_a"],
                "username_b": pair["username_b"],
                "algorithmic_confidence": pair["composite_score"],
                "evidence": pair["evidence"][:5],  # Top 5 evidence items
                "signals": {
                    "username_similarity": pair["signals"]["username_similarity"]["score"],
                    "platform_overlap": pair["signals"]["platform_overlap"]["score"],
                    "behavioral_fingerprint": pair["signals"]["behavioral_fingerprint"]["score"],
                    "metadata_crossref": pair["signals"]["metadata_crossref"]["score"],
                },
            })

        prompt = f"""You are an elite Open Source Intelligence (OSINT) analyst performing cross-identity correlation.

I searched for multiple usernames across hundreds of online platforms using Sherlock and Maigret.
Your task is to analyze the results and determine which usernames likely belong to the SAME real person.

## Usernames Investigated
{json.dumps(username_summaries, indent=2)}

## Algorithmic Pre-Analysis (Pairwise Scores)
{json.dumps(pair_summaries, indent=2)}

## Existing Clusters (from algorithmic analysis)
{json.dumps(algorithmic_analysis.get("clusters", []), indent=2)}

## Your Task

Produce a JSON response with these exact keys:

{{
  "narrative": "A 2-3 paragraph professional intelligence summary explaining your cross-identity correlation findings. Reference specific platforms, behavioral patterns, and naming conventions. Be specific about WHY you believe identities are or are not linked.",
  
  "clusters": [
    {{
      "members": ["username1", "username2"],
      "confidence": 0.85,
      "label": "Primary Identity Cluster",
      "reasoning": "One sentence explaining this cluster."
    }}
  ],
  
  "enhanced_pairs": [
    {{
      "username_a": "user1",
      "username_b": "user2",
      "llm_confidence": 0.82,
      "key_insight": "One-sentence key insight about this pair's correlation."
    }}
  ]
}}

Rules:
- confidence values are floats between 0.0 and 1.0
- You may adjust the algorithmic confidence scores based on your analysis
- If you see strong signals the algorithm missed (e.g., name pattern analysis), add them
- Be concise but specific — cite platform names and patterns
- Return ONLY valid JSON with no markdown formatting or code fences
"""

        response = model.generate_content(prompt)
        response_text = response.text.strip()

        # Clean any markdown formatting the LLM might add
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
            "narrative": result.get("narrative", "LLM analysis completed but no narrative was generated."),
            "clusters": result.get("clusters", algorithmic_analysis.get("clusters", [])),
            "enhanced_pairs": result.get("enhanced_pairs", []),
        }

    except json.JSONDecodeError:
        # LLM returned non-JSON — use the raw text as narrative
        return {
            "llm_available": True,
            "narrative": response_text if 'response_text' in dir() else "LLM response could not be parsed.",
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
