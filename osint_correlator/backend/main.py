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
            "Profile-level forensic analysis reveals a strong identity link between 'johndoe123' and 'jdoe_dev'. "
            "The most compelling evidence is a shared Gravatar email hash (abc123def456) found on both WordPress profiles, "
            "indicating both accounts are registered to the same email address. Additionally, the jdoe_dev GitHub profile "
            "explicitly cross-links to 'johndoe123' via its linked usernames metadata — a direct declaration of shared ownership. "
            "Fullname analysis further supports the link: both identities consistently use variations of 'John Doe' across "
            "GitHub, Twitter, and Dev.to, with exact matches for 'John D.' on Dev.to and Twitter.\n\n"
            "In contrast, 'xgamer_wolf99' shares no meaningful metadata with either identity. No fullname matches, no shared "
            "avatar images, no cross-linked usernames, and no email hash overlaps were found. The only weak signals are shared "
            "video platform tags (YouTube, Twitch) and rough account creation date proximity — both are insufficient for "
            "identity correlation. The platform overlap between johndoe123 and xgamer_wolf99 on Chess.com, Twitch, and YouTube "
            "actually acts as a negative signal, suggesting these are distinct individuals who happen to use common mainstream services."
        ),
        "clusters": [
            {
                "members": ["johndoe123", "jdoe_dev"],
                "confidence": 0.87,
                "label": "Linked Developer Identity",
                "reasoning": "Same Gravatar email hash on WordPress, explicit cross-link on GitHub, and matching fullnames ('John Doe' / 'John D.') across multiple platforms.",
                "matching_profiles": [
                    "johndoe123@WordPressOrg ↔ jdoe_dev@WordPressOrg (same Gravatar email hash)",
                    "johndoe123@LinkedIn ↔ jdoe_dev@GitHub (cross-linked username)",
                    "johndoe123@Dev.to ↔ jdoe_dev@Twitter (exact fullname 'John D.')",
                ]
            },
            {
                "members": ["xgamer_wolf99"],
                "confidence": 0.12,
                "label": "Isolated Gaming Identity",
                "reasoning": "No shared metadata (fullnames, avatars, email hashes, or cross-links) with either other identity. Gaming/streaming profile is distinct."
            }
        ],
        "enhanced_pairs": [
            {
                "username_a": "johndoe123",
                "username_b": "jdoe_dev",
                "llm_confidence": 0.87,
                "key_insight": "Shared Gravatar email hash on WordPress confirms same email. GitHub profile cross-links to johndoe123. Fullname 'John D.' matches exactly on Dev.to and Twitter."
            },
            {
                "username_a": "johndoe123",
                "username_b": "xgamer_wolf99",
                "llm_confidence": 0.08,
                "key_insight": "No metadata matches. Platform overlap on Chess.com/Twitch/YouTube is a negative signal. Different naming conventions, no shared identity markers."
            },
            {
                "username_a": "jdoe_dev",
                "username_b": "xgamer_wolf99",
                "llm_confidence": 0.05,
                "key_insight": "Only weak creation date proximity (~2020 vs ~2021). No fullname, avatar, cross-link, or email hash matches. Distinct identities."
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
