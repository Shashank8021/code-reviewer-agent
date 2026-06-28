import hmac
import hashlib
import asyncio
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from agent.graph import review_graph

app = FastAPI(title="Code Reviewer Bot", version="1.0.0")

WEBHOOK_SECRET = "mysecret123"


def verify_signature(payload_body: bytes, signature_header: str) -> bool:
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = signature_header[7:]
    actual = hmac.new(
        WEBHOOK_SECRET.encode("utf-8"),
        payload_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(actual, expected)  # prevents timing attacks


async def run_review_pipeline(owner: str, repo: str, pr_number: int):
    print(f"\nReviewing PR #{pr_number} in {owner}/{repo}...")
    initial_state = {
        "owner": owner,
        "repo": repo,
        "pr_number": pr_number,
        "status": "starting",
        "error_message": None,
        "review_url": None,
    }
    try:
        # LangGraph is sync so we run it in executor to avoid blocking
        loop = asyncio.get_event_loop()
        final_state = await loop.run_in_executor(
            None,
            lambda: review_graph.invoke(initial_state)
        )
        comments = final_state.get("final_comments", [])
        print(f"Done. {len(comments)} comment(s) posted.")
    except Exception as e:
        print(f"Pipeline error: {e}")


@app.post("/webhook")
async def webhook(request: Request, background_tasks: BackgroundTasks):
    payload_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not verify_signature(payload_body, signature):
        raise HTTPException(status_code=401, detail="Invalid signature")
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    event_type = request.headers.get("X-GitHub-Event", "")
    if event_type != "pull_request":
        return JSONResponse({"message": f"Ignoring event: {event_type}"}, status_code=200)
    action = payload.get("action", "")
    if action not in ("opened", "synchronize"):
        return JSONResponse({"message": f"Ignoring action: {action}"}, status_code=200)
    pr_number = payload["pull_request"]["number"]
    owner = payload["repository"]["owner"]["login"]
    repo = payload["repository"]["name"]
    print(f"PR #{pr_number} {action} in {owner}/{repo}")
    # respond 200 immediately, GitHub times out after 10s
    background_tasks.add_task(run_review_pipeline, owner, repo, pr_number)
    return JSONResponse({
        "message": f"Review started for PR #{pr_number}",
        "pr": pr_number,
        "repo": f"{owner}/{repo}",
    }, status_code=200)


@app.get("/")
async def health_check():
    return {"status": "running", "service": "Code Reviewer Bot", "version": "1.0.0"}