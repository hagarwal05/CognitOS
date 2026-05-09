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
    # Simulated profiles for 3 usernames
    profiles_by_username = {
        "johndoe123": [
            {"platform": "GitHub", "url": "https://github.com/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "LinkedIn", "url": "https://linkedin.com/in/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Twitter", "url": "https://twitter.com/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Medium", "url": "https://medium.com/@johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Stack Overflow", "url": "https://stackoverflow.com/users/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Docker Hub", "url": "https://hub.docker.com/u/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "HackerRank", "url": "https://hackerrank.com/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Dev.to", "url": "https://dev.to/johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {}},
            {"platform": "Reddit", "url": "https://reddit.com/user/johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {}},
            {"platform": "Kaggle", "url": "https://kaggle.com/johndoe123", "username": "johndoe123", "source": "maigret", "metadata": {}},
            {"platform": "Chess.com", "url": "https://chess.com/member/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "YouTube", "url": "https://youtube.com/@johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Twitch", "url": "https://twitch.tv/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Pinterest", "url": "https://pinterest.com/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
            {"platform": "Behance", "url": "https://behance.net/johndoe123", "username": "johndoe123", "source": "sherlock", "metadata": {}},
        ],
        "jdoe_dev": [
            {"platform": "GitHub", "url": "https://github.com/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "GitLab", "url": "https://gitlab.com/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "Stack Overflow", "url": "https://stackoverflow.com/users/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "Docker Hub", "url": "https://hub.docker.com/u/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "HackerRank", "url": "https://hackerrank.com/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "LinkedIn", "url": "https://linkedin.com/in/jdoe-dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
            {"platform": "Medium", "url": "https://medium.com/@jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {}},
            {"platform": "Dev.to", "url": "https://dev.to/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {}},
            {"platform": "Kaggle", "url": "https://kaggle.com/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {}},
            {"platform": "HuggingFace", "url": "https://huggingface.co/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {}},
            {"platform": "Reddit", "url": "https://reddit.com/user/jdoe_dev", "username": "jdoe_dev", "source": "maigret", "metadata": {}},
            {"platform": "Twitter", "url": "https://twitter.com/jdoe_dev", "username": "jdoe_dev", "source": "sherlock", "metadata": {}},
        ],
        "xgamer_wolf99": [
            {"platform": "Steam", "url": "https://steamcommunity.com/id/xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Twitch", "url": "https://twitch.tv/xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Xbox Gamertag", "url": "https://xboxgamertag.com/search/xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Discord", "url": "https://discord.com", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Chess.com", "url": "https://chess.com/member/xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Kick", "url": "https://kick.com/xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "YouTube", "url": "https://youtube.com/@xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Reddit", "url": "https://reddit.com/user/xgamer_wolf99", "username": "xgamer_wolf99", "source": "maigret", "metadata": {}},
            {"platform": "TikTok", "url": "https://tiktok.com/@xgamer_wolf99", "username": "xgamer_wolf99", "source": "sherlock", "metadata": {}},
            {"platform": "Rumble", "url": "https://rumble.com/user/xgamer_wolf99", "username": "xgamer_wolf99", "source": "maigret", "metadata": {}},
        ],
    }

    # Run the real correlation engine on the mock profiles
    algorithmic_analysis = correlate_identities(profiles_by_username)

    # Pre-computed LLM-style analysis for demo
    llm_analysis = {
        "llm_available": True,
        "narrative": (
            "Cross-identity analysis reveals a strong correlation between 'johndoe123' and 'jdoe_dev'. "
            "Both identities share a highly overlapping digital footprint across developer-centric platforms including "
            "GitHub, Stack Overflow, Docker Hub, HackerRank, Kaggle, Medium, and Dev.to — an unusually specific constellation "
            "that suggests a professional software engineer maintaining both a personal and a developer-branded identity. "
            "The username structure itself is revealing: 'johndoe123' follows a common firstname-lastname-number convention, "
            "while 'jdoe_dev' uses a firstname-initial/lastname abbreviation with a professional '_dev' suffix — a pattern "
            "frequently observed when individuals create secondary handles for technical communities.\n\n"
            "In contrast, 'xgamer_wolf99' presents a fundamentally different behavioral profile. This identity is anchored "
            "in gaming and streaming platforms (Steam, Xbox, Kick, Twitch) with minimal overlap in professional or developer spaces. "
            "The username convention — combining a gaming prefix 'xgamer' with an avatar-style handle 'wolf99' — is structurally "
            "dissimilar from the other two identities. The only shared platforms (YouTube, Reddit, Twitch) are mainstream services "
            "used by diverse demographics and carry low correlation weight. Based on behavioral fingerprinting and naming analysis, "
            "'xgamer_wolf99' is assessed as a distinct, unrelated individual with high confidence."
        ),
        "clusters": [
            {
                "members": ["johndoe123", "jdoe_dev"],
                "confidence": 0.87,
                "label": "Linked Developer Identity",
                "reasoning": "Strong platform overlap across niche developer tools, compatible naming conventions (john doe → jdoe), and matching behavioral fingerprint in the developer/professional category."
            },
            {
                "members": ["xgamer_wolf99"],
                "confidence": 0.12,
                "label": "Isolated Gaming Identity",
                "reasoning": "Distinct behavioral profile centered on gaming/streaming with no meaningful overlap in naming patterns or niche platform usage with the other identities."
            }
        ],
        "enhanced_pairs": [
            {
                "username_a": "johndoe123",
                "username_b": "jdoe_dev",
                "llm_confidence": 0.87,
                "key_insight": "Both share 9+ developer platforms and use compatible name patterns (john doe ↔ jdoe), strongly suggesting the same individual with personal vs. professional handles."
            },
            {
                "username_a": "johndoe123",
                "username_b": "xgamer_wolf99",
                "llm_confidence": 0.08,
                "key_insight": "No meaningful name correlation and divergent platform categories (developer vs. gaming) indicate distinct individuals."
            },
            {
                "username_a": "jdoe_dev",
                "username_b": "xgamer_wolf99",
                "llm_confidence": 0.05,
                "key_insight": "Entirely different naming conventions and behavioral fingerprints with zero overlap on niche platforms."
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
