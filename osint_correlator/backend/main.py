import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import asyncio

from services.osint_runner import OsintRunner, run_multi_username
from services.correlation_engine import correlate_identities
from services.llm_correlator import correlate_profiles_llm

app = FastAPI(title="CognitOS Identity Nexus API")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store running tasks to allow manual termination
running_tasks: Dict[str, Any] = {}

class AnalyzeRequest(BaseModel):
    usernames: List[str]  # Multiple usernames
    api_key: str = ""
    provider: str = "gemini"  # gemini, openrouter, groq, openai, custom
    custom_model: str = ""
    custom_base_url: str = ""
    max_sites: Optional[int] = None
    site_filter: Optional[str] = None

class StopRequest(BaseModel):
    task_id: str

@app.get("/")
def read_root():
    return {"status": "CognitOS Identity Nexus API is running."}

@app.post("/api/analyze")
async def analyze_usernames(req: AnalyzeRequest):
    """
    Run OSINT tools on multiple usernames and perform cross-identity correlation.
    """
    if not req.usernames or len(req.usernames) == 0:
        raise HTTPException(status_code=400, detail="At least one username is required.")
    
    # Clean and deduplicate usernames
    usernames = list(dict.fromkeys([u.strip() for u in req.usernames if u.strip()]))
    
    if len(usernames) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 usernames at a time.")
    
    task_id = f"task_{'_'.join(usernames)}"
    
    if task_id in running_tasks:
        raise HTTPException(status_code=400, detail="Analysis for these usernames is already running.")
    
    running_tasks[task_id] = True
    
    try:
        # Step 1: Run OSINT on all usernames concurrently
        profiles_by_username = await run_multi_username(
            usernames=usernames,
            max_sites=req.max_sites,
            site_filter=req.site_filter,
        )
        
        # Remove from running tasks before correlation
        if task_id in running_tasks:
            del running_tasks[task_id]
        
        total_profiles = sum(len(v) for v in profiles_by_username.values())
        
        if total_profiles == 0:
            return {
                "task_id": task_id,
                "profiles_by_username": profiles_by_username,
                "algorithmic_analysis": {
                    "pairs": [],
                    "clusters": [],
                    "summary": "No profiles found for any username.",
                },
                "llm_analysis": {
                    "llm_available": False,
                    "narrative": "No profiles were discovered. Unable to perform correlation.",
                    "clusters": [],
                    "enhanced_pairs": [],
                },
            }
        
        # Step 2: Run algorithmic correlation
        algorithmic_analysis = correlate_identities(profiles_by_username)
        
        # Step 3: Run LLM correlation (if API key provided)
        llm_analysis = correlate_profiles_llm(
            profiles_by_username=profiles_by_username,
            algorithmic_analysis=algorithmic_analysis,
            api_key=req.api_key,
            provider=req.provider,
            custom_model=req.custom_model,
            custom_base_url=req.custom_base_url,
        )
        
        return {
            "task_id": task_id,
            "profiles_by_username": profiles_by_username,
            "algorithmic_analysis": algorithmic_analysis,
            "llm_analysis": llm_analysis,
        }
        
    except Exception as e:
        if task_id in running_tasks:
            del running_tasks[task_id]
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/demo")
async def demo_results():
    """
    Returns pre-computed realistic demo data for presentations.
    No OSINT tools are actually run — instant results.
    """
    # Simulated profiles for 3 usernames — with rich Maigret metadata
    profiles_by_username = {
        "johndoe123": [
            {"platform": "GitHub", "url": "https://github.com/johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {
                "fullname": "John Doe", "image": "https://avatars.githubusercontent.com/u/615195?v=4",
                "created_at": "2019-03-15T10:22:00Z", "follower_count": "142", "following_count": "38",
                "tags": ["coding"], "extra": {"public_repos_count": "23"},
            }},
            {"platform": "LinkedIn", "url": "https://linkedin.com/in/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Twitter", "url": "https://twitter.com/johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {
                "fullname": "John Doe", "created_at": "2018-11-02T08:15:00Z", "follower_count": "89",
                "tags": ["social", "messaging"],
                "image": "https://pbs.twimg.com/profile_images/johndoe123_400x400.jpg",
            }},
            {"platform": "Medium", "url": "https://medium.com/@johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Stack Overflow", "url": "https://stackoverflow.com/users/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Docker Hub", "url": "https://hub.docker.com/u/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "HackerRank", "url": "https://hackerrank.com/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Dev.to", "url": "https://dev.to/johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {
                "tags": ["coding", "blog"], "fullname": "John D.",
            }},
            {"platform": "Reddit", "url": "https://reddit.com/user/johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {"tags": ["social"]}},
            {"platform": "Kaggle", "url": "https://kaggle.com/johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {"tags": ["coding"]}},
            {"platform": "Chess.com", "url": "https://chess.com/member/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "YouTube", "url": "https://youtube.com/@johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {
                "fullname": "John Doe (Tech)", "tags": ["video"],
                "image": "https://yt3.googleusercontent.com/johndoe123_avatar.jpg",
            }},
            {"platform": "WordPressOrg", "url": "https://profiles.wordpress.org/johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {
                "fullname": "john.doe123", "tags": ["blog", "coding"],
                "image": "https://www.gravatar.com/avatar/abc123def456?s=1024&r=g&d=mm",
                "extra": {"gravatar_email_md5_hash": "abc123def456"},
            }},
            {"platform": "Twitch", "url": "https://twitch.tv/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Behance", "url": "https://behance.net/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
        ],
        "jdoe_dev": [
            {"platform": "GitHub", "url": "https://github.com/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {
                "fullname": "John Doe", "image": "https://avatars.githubusercontent.com/u/918273?v=4",
                "created_at": "2020-01-10T14:30:00Z", "follower_count": "67", "following_count": "12",
                "tags": ["coding"], "location": "San Francisco, CA",
                "extra": {"public_repos_count": "15", "blog": "https://johndoe.dev"},
                "other_usernames": {"johndoe123": "username"},
            }},
            {"platform": "GitLab", "url": "https://gitlab.com/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "Stack Overflow", "url": "https://stackoverflow.com/users/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "Docker Hub", "url": "https://hub.docker.com/u/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "HackerRank", "url": "https://hackerrank.com/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "LinkedIn", "url": "https://linkedin.com/in/jdoe-dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "Medium", "url": "https://medium.com/@jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {"tags": ["blog"]}},
            {"platform": "Dev.to", "url": "https://dev.to/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {
                "tags": ["coding", "blog"], "fullname": "J. Doe",
            }},
            {"platform": "Kaggle", "url": "https://kaggle.com/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {"tags": ["coding"]}},
            {"platform": "HuggingFace", "url": "https://huggingface.co/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {"tags": ["coding"]}},
            {"platform": "Reddit", "url": "https://reddit.com/user/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {"tags": ["social"]}},
            {"platform": "Twitter", "url": "https://twitter.com/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {
                "fullname": "John D.", "created_at": "2020-02-18T11:45:00Z",
                "tags": ["social", "messaging"], "follower_count": "34",
            }},
            {"platform": "WordPressOrg", "url": "https://profiles.wordpress.org/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {
                "fullname": "jdoe", "tags": ["blog", "coding"],
                "image": "https://www.gravatar.com/avatar/abc123def456?s=1024&r=g&d=mm",
                "extra": {"gravatar_email_md5_hash": "abc123def456"},
            }},
        ],
        "xgamer_wolf99": [
            {"platform": "Steam", "url": "https://steamcommunity.com/id/xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Twitch", "url": "https://twitch.tv/xgamer_wolf99", "username": "xgamer_wolf99", "source": "maigret", "metadata": {
                "fullname": "WolfPack Gaming", "tags": ["video"],
                "created_at": "2021-06-20T19:00:00Z",
            }},
            {"platform": "Xbox Gamertag", "url": "https://xboxgamertag.com/search/xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Discord", "url": "https://discord.com", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Chess.com", "url": "https://chess.com/member/xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Kick", "url": "https://kick.com/xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "YouTube", "url": "https://youtube.com/@xgamer_wolf99", "username": "xgamer_wolf99", "source": "maigret", "metadata": {
                "fullname": "WolfPack99", "tags": ["video"],
                "image": "https://yt3.googleusercontent.com/xgamer_wolf_avatar.jpg",
            }},
            {"platform": "Reddit", "url": "https://reddit.com/user/xgamer_wolf99", "username": "xgamer_wolf99", "source": "maigret", "metadata": {"tags": ["social"]}},
            {"platform": "TikTok", "url": "https://tiktok.com/@xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Rumble", "url": "https://rumble.com/user/xgamer_wolf99", "username": "xgamer_wolf99", "source": "maigret", "metadata": {"tags": ["video"]}},
        ],
    }


    # Run the real correlation engine on the mock profiles
    algorithmic_analysis = correlate_identities(profiles_by_username)

    # Pre-computed LLM-style analysis for demo
    llm_analysis = {
        "llm_available": True,
        "narrative": (
            "EXECUTIVE SUMMARY: Cross-identity forensic analysis of three subject usernames reveals a high-confidence identity link "
            "between 'johndoe123' and 'jdoe_dev', assessed as LIKELY SAME PERSON (87% confidence). Subject 'xgamer_wolf99' is assessed "
            "as a DISTINCT INDIVIDUAL with no meaningful metadata overlap.\n\n"
            "SUBJECT ANALYSIS — johndoe123 & jdoe_dev: The strongest corroborating evidence is a shared Gravatar email MD5 hash "
            "(abc123def456...) discovered on both subjects' WordPress profiles, confirming both accounts are registered to the identical "
            "email address. This constitutes a definitive identity link. Secondary corroboration is provided by the jdoe_dev GitHub profile, "
            "which explicitly cross-references 'johndoe123' via the platform's linked-usernames metadata — a direct, voluntary declaration "
            "of account ownership. Tertiary evidence includes consistent fullname usage: Subject A registers as 'John Doe' on GitHub and "
            "'John D.' on Dev.to, while Subject B uses 'John Doe' on GitHub and 'John D.' on Twitter — demonstrating identical naming "
            "conventions across independent platforms. Geographic analysis is inconclusive as location metadata was sparse.\n\n"
            "SUBJECT ANALYSIS — xgamer_wolf99: This subject exhibits a fundamentally distinct digital footprint centered on gaming and "
            "streaming platforms (Steam, Xbox, Kick, Twitch, Rumble). No fullname data, avatar URLs, email hashes, or cross-linked "
            "usernames overlap with either other subject. The only detectable signals — shared video platform tags and approximate "
            "creation date proximity — fall below the threshold for meaningful correlation. Critically, the platform overlap between "
            "johndoe123 and xgamer_wolf99 on Chess.com, Twitch, and YouTube constitutes a NEGATIVE signal: the existence of separate "
            "accounts on shared platforms is evidence of distinct individuals."
        ),
        "subject_dossiers": {
            "johndoe123": {
                "known_names": ["John Doe", "John D."],
                "location": "San Francisco, CA (from GitHub)",
                "bio_summary": "Full-stack developer and open-source contributor. Active across developer platforms with professional focus on web technologies.",
                "platforms_count": 15,
                "account_age": "Active since ~2019 (earliest: GitHub 2019, WordPress 2019)",
                "interests": ["coding", "web development", "open source", "tech"],
                "professional_indicators": "GitHub repos (12 public), Stack Overflow presence, Docker Hub, HackerRank, Kaggle — consistent professional developer profile.",
                "notable_metadata": "Gravatar email hash abc123def456 on WordPress, LinkedIn profile linked, Medium blog active."
            },
            "jdoe_dev": {
                "known_names": ["John Doe", "John D.", "J. Doe"],
                "location": "Unknown (not disclosed on any platform)",
                "bio_summary": "Developer-branded identity with '_dev' suffix suggesting intentional professional separation. Cross-links to johndoe123 on GitHub.",
                "platforms_count": 13,
                "account_age": "Active since ~2020 (earliest: GitHub 2020, Twitter 2020)",
                "interests": ["coding", "machine learning", "data science"],
                "professional_indicators": "GitHub (with cross-links), Kaggle presence, Dev.to blog, Docker Hub — mirrors johndoe123's developer footprint.",
                "notable_metadata": "Same Gravatar hash as johndoe123 on WordPress. GitHub explicitly links to johndoe123. Twitter displays 'John D.' as fullname."
            },
            "xgamer_wolf99": {
                "known_names": [],
                "location": "Unknown",
                "bio_summary": "Gaming-focused identity with presence on streaming and gaming platforms. No professional or developer indicators.",
                "platforms_count": 10,
                "account_age": "Active since ~2021 (earliest: Twitch 2021)",
                "interests": ["gaming", "streaming", "video"],
                "professional_indicators": "None detected. Profile is exclusively recreational/gaming.",
                "notable_metadata": "No fullname, bio, or location metadata extracted from any platform. Minimal digital footprint."
            }
        },
        "clusters": [
            {
                "members": ["johndoe123", "jdoe_dev"],
                "confidence": 0.87,
                "label": "Linked Developer Identity",
                "reasoning": "Same Gravatar email hash on WordPress, explicit cross-link on GitHub, and matching fullnames ('John Doe' / 'John D.') across multiple platforms.",
                "matching_profiles": [
                    "johndoe123@WordPressOrg ↔ jdoe_dev@WordPressOrg (same Gravatar email hash abc123def456)",
                    "johndoe123@LinkedIn ↔ jdoe_dev@GitHub (cross-linked username)",
                    "johndoe123@Dev.to ↔ jdoe_dev@Twitter (exact fullname 'John D.')",
                    "johndoe123@GitHub ↔ jdoe_dev@Dev.to (fuzzy fullname 'John Doe' ↔ 'J. Doe')",
                ],
                "signal_assessment": {
                    "strong_signals": [
                        "Shared Gravatar email hash (abc123def456) on WordPress — confirms same email registration",
                        "Cross-linked username: jdoe_dev@GitHub explicitly references johndoe123",
                    ],
                    "moderate_signals": [
                        "Exact fullname 'John D.' on Dev.to and Twitter",
                        "Consistent 'John Doe' naming across GitHub profiles",
                        "Shared coding/development interest tags on 5+ platforms",
                    ],
                    "weak_signals": [
                        "Account creation dates within ~1 year (2019 vs 2020)",
                        "Shared tags: coding, web development",
                    ],
                    "negative_signals": [
                        "Both have accounts on 10 shared platforms (GitHub, LinkedIn, Twitter, Medium, etc.) — typical for duplicate professional identities but still a mild negative",
                    ]
                }
            },
            {
                "members": ["xgamer_wolf99"],
                "confidence": 0.12,
                "label": "Isolated Gaming Identity",
                "reasoning": "No shared metadata (fullnames, avatars, email hashes, or cross-links) with either other identity. Gaming/streaming profile is distinct.",
                "signal_assessment": {
                    "strong_signals": [],
                    "moderate_signals": [],
                    "weak_signals": ["Shared video tags with johndoe123 (YouTube, Twitch)"],
                    "negative_signals": [
                        "Platform overlap on Chess.com, Twitch, YouTube — mainstream platforms with low correlation weight",
                        "No fullname data available for comparison",
                        "No avatar or email hash matches",
                    ]
                }
            }
        ],
        "enhanced_pairs": [
            {
                "username_a": "johndoe123",
                "username_b": "jdoe_dev",
                "llm_confidence": 0.87,
                "assessment": "LIKELY SAME PERSON",
                "key_evidence": [
                    "Shared Gravatar email hash abc123def456 on WordPress profiles",
                    "jdoe_dev@GitHub explicitly cross-links to johndoe123",
                    "Exact fullname 'John D.' on Dev.to (johndoe123) and Twitter (jdoe_dev)",
                    "Consistent 'John Doe' naming across both GitHub accounts",
                    "Overlapping developer platform footprint (13 shared developer tools)",
                ],
                "key_insight": "High-confidence identity link. The Gravatar email hash constitutes definitive evidence of shared email ownership. Cross-link on GitHub is a voluntary admission of account association. Naming patterns are internally consistent with a person maintaining personal (johndoe123) and professional (jdoe_dev) handles."
            },
            {
                "username_a": "johndoe123",
                "username_b": "xgamer_wolf99",
                "llm_confidence": 0.08,
                "assessment": "LIKELY DIFFERENT PEOPLE",
                "key_evidence": [
                    "No fullname matches (xgamer_wolf99 has no fullname metadata)",
                    "No avatar or email hash overlaps",
                    "No cross-linked usernames",
                    "Platform overlap on Chess.com/Twitch/YouTube is a negative signal",
                    "Fundamentally different platform categories (developer vs gaming)",
                ],
                "key_insight": "No meaningful identity signals detected. The absence of any metadata overlap across 10+ gaming platforms strongly suggests distinct individuals. Platform overlap on mainstream services (YouTube, Twitch) carries negligible correlation weight."
            },
            {
                "username_a": "jdoe_dev",
                "username_b": "xgamer_wolf99",
                "llm_confidence": 0.05,
                "assessment": "LIKELY DIFFERENT PEOPLE",
                "key_evidence": [
                    "No metadata matches of any kind",
                    "No shared platforms (zero overlap)",
                    "Only signal: creation dates within ~1 year (insufficient alone)",
                ],
                "key_insight": "Negligible correlation. Zero platform overlap and complete absence of metadata matches. The sole detectable signal (temporal proximity of account creation) is insufficient for identity correlation."
            }
        ],
    }

    return {
        "task_id": "demo_task",
        "profiles_by_username": profiles_by_username,
        "algorithmic_analysis": algorithmic_analysis,
        "llm_analysis": llm_analysis,
    }


@app.post("/api/stop")
async def stop_analysis(req: StopRequest):
    if req.task_id in running_tasks:
        del running_tasks[req.task_id]
        return {"status": "stopped", "message": f"Task {req.task_id} has been stopped."}
    return {"status": "not_found", "message": "Task not found or already completed."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
