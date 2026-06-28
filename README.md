# Code Reviewer Agent

A GitHub Pull Request review tool that automatically analyzes PRs, retrieves relevant code context, and posts inline review comments on GitHub.

## Architecture

```
GitHub PR Event (Webhook)
        │
        ▼
LangGraph Pipeline
fetch_pr → build_rag → review → judge → post_comments
        │
        ▼
Inline GitHub PR Comments
```

## Features

- Retrieves relevant code context using sentence-transformers and ChromaDB
- Reviews pull requests using Gemini 2.5 Flash
- Validates review comments using Mistral AI to reduce false positives
- Posts inline review comments on the corresponding PR lines
- Uses LangGraph for workflow orchestration
- FastAPI webhook for automatic PR processing

## Tech Stack

| Component | Technology |
|-----------|------------|
| Review Model | Gemini 2.5 Flash |
| Validation Model | Mistral AI (mistral-small) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Vector Store | ChromaDB |
| Structured Output | Pydantic v2 |
| Workflow | LangGraph |
| GitHub Integration | GitHub Apps |
| Web Server | FastAPI + Uvicorn |

## Project Structure

```
code_reviewer_project/
├── github_client/
│   ├── pr_fetcher.py
│   └── pr_commenter.py
├── diff_parser/
│   └── parser.py
├── rag/
│   ├── fetcher.py
│   ├── chunker.py
│   └── embedder.py
├── reviewer/
│   ├── schemas.py
│   ├── prompts.py
│   ├── gemini_reviewer.py
│   └── judge.py
├── agent/
│   ├── state.py
│   ├── nodes.py
│   └── graph.py
├── webhook.py
├── main.py
└── config.py
```

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/Shashank8021/code-reviewer-agent
cd code-reviewer-agent
pip install -r requirements.txt
```

### 2. Create a GitHub App

- Create a GitHub App under **Developer Settings**
- Grant **Pull Requests (Read & Write)** and **Contents (Read)** permissions
- Download the private key and save it as `private_key.pem`
- Install the app on the target repository
- Note the Installation ID

### 3. Configure environment variables

```bash
cp .env.example .env
```

### 4. Run locally

```bash
python main.py
```

### 5. Run as a webhook server

```bash
uvicorn webhook:app --port 8000
ngrok http 8000
```

## Environment Variables

```text
GITHUB_APP_ID=your_app_id
GITHUB_INSTALLATION_ID=your_installation_id
GITHUB_PRIVATE_KEY_PATH=private_key.pem

TEST_REPO_OWNER=your_username
TEST_REPO_NAME=your_repo
TEST_PR_NUMBER=1

GEMINI_API_KEY=your_gemini_key
MISTRAL_API_KEY=your_mistral_key
```

## Workflow

1. Authenticate with GitHub using a GitHub App.
2. Fetch the pull request diff and metadata.
3. Parse the diff into reviewable chunks.
4. Retrieve relevant code context from ChromaDB.
5. Generate review comments using Gemini.
6. Validate comments using Mistral.
7. Post approved comments as inline GitHub reviews.

## Example

Example review generated for a test pull request:

- High: Hardcoded password detected
- High: Possible division by zero
- High: Missing bounds check
- Medium: Missing input validation
- Medium: Duplicate entries not handled