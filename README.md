# NewsAgent

An AI-powered news research application that uses a multi-agent CrewAI workflow to find recent information, compare sources, and generate structured, cited Markdown briefings for a selected topic, category, and country.

The project provides both a command-line interface and a local browser UI. Generated reports are saved as Markdown and retained in a browsable local briefing archive.

**Project status:** Completed learning/project prototype  
**Primary language:** Python  
**AI framework:** CrewAI  
**Interface:** Local web UI and CLI

## Project Summary

Integrated existing AI and web-search tools into a Python news briefing application. Connected CrewAI’s sequential research and reporting workflow with Tavily, Serper, and DuckDuckGo search, then built a local web interface, SQLite-backed user accounts, per-user briefing history, and Markdown/Mermaid report rendering. Added automated tests for account handling, search behavior, and report formatting. Developed with assistance from GitHub Copilot.

## Highlights

- Runs sequential AI agents for research and report generation
- Searches the web through Tavily, Serper, or DuckDuckGo fallback
- Supports 10 news categories and country-specific research
- Produces structured briefings with overview, key points, risks, examples, Mermaid diagram, summary, and sources
- Renders Mermaid diagrams and Markdown in the browser
- Archives every generated briefing locally with topic, country, category, and timestamp
- Supports local account registration and login with SQLite
- Keeps generated briefing history separate for each signed-in user
- Includes unit tests for search-provider behavior and report formatting

## How It Works

1. A user enters a topic, category, and country through the CLI or browser UI.
2. The **Researcher** agent uses `web_search` to collect recent sources and supporting evidence.
3. The **Reporting Analyst** agent converts the findings into a concise Markdown briefing.
4. The report is post-processed to ensure required sections exist and Mermaid labels use valid quoting.
5. The final report is written to `notes.md` and archived in `saved_briefings/`.

```text
User input
   |
   v
Research Agent + Web Search
   |
   v
Reporting Analyst
   |
   v
Post-processing
   |
   v
notes.md + saved_briefings/index.json
```

## Features

### Web Interface

- Category tabs for Top Stories, Business, Sports, Crime, Technology, Politics, Entertainment, Health, Science, and World
- Country selection with a global fallback
- Rendered Markdown preview and Mermaid diagram support
- Download for the latest generated briefing
- Local history for viewing or downloading previous reports
- Local account registration and login

### Research and Citations

- Uses Tavily when `TAVILY_API_KEY` is available
- Falls back to Serper when `SERPER_API_KEY` is available
- Uses DuckDuckGo HTML search when no API key is configured
- Formats numbered results with titles, URLs, source, date, and snippets
- Adds a post-processing warning when the report contains no detected source links

### Report Formatting

The generated briefing is normalized into:

- `## Overview`
- `## Pictorial representation`
- `## Key points`
- `## Examples`
- `## Risks and open questions`
- `## Summary`
- `## Sources`

Missing sections receive a fallback placeholder, and unquoted Mermaid node labels are corrected before the report is shown or saved.

## Tech Stack

- **Python 3.10-3.12**
- **CrewAI 1.9.3** for multi-agent orchestration
- **Pydantic** for search-tool input validation
- **Standard-library HTTP server** for the browser UI
- **HTML, CSS, JavaScript, and Mermaid.js** for the frontend
- **Tavily, Serper, or DuckDuckGo** for web search
- **OpenAI-compatible credentials** for CrewAI model access
- **Python `unittest`** for automated tests
- **SQLite** for local account storage

## Project Structure

```text
src/news_agent/
  accounts.py             # SQLite accounts and PBKDF2 password verification
  storage.py              # Per-user briefing archive and JSON index
  crew.py                 # Defines the two-agent sequential CrewAI workflow
  main.py                 # CLI entry point and report post-processing
  ui.py                   # Local web interface and HTTP routes
  storage.py              # Briefing archive and JSON index
  config/
    agents.yaml           # Agent roles, goals, and backstories
    tasks.yaml            # Research and reporting instructions
  tools/
    web_search_tool.py    # Tavily, Serper, and DuckDuckGo search providers
tests/
  test_web_search_tool.py
  test_report_postprocessing.py
  test_mermaid_formatting.py
  test_accounts.py
Dockerfile
k8s/
.github/workflows/local-kubernetes.yml
```

## Setup

### 1. Requirements

- Python 3.10 or newer, but less than 3.14
- [UV](https://docs.astral.sh/uv/) for dependency management

Install UV:

```bash
pip install uv
```

### 2. Install

```bash
git clone <repository-url>
cd news_agent
uv sync
```

### 3. Configure environment variables

Create or update `.env` in the project root.

```dotenv
OPENAI_API_KEY=your_openai_api_key

# Optional: used in this priority order
TAVILY_API_KEY=your_tavily_api_key
SERPER_API_KEY=your_serper_api_key
```

At least one LLM provider credential must be available for CrewAI to run. Web search API keys are optional; if neither search key is set, the application uses DuckDuckGo fallback.

## Deploy to a Local Kubernetes Cluster

The project includes a Kind cluster configuration, Kubernetes deployment manifests, a container image, and a GitHub Actions workflow. The workflow runs on a **self-hosted runner on your Mac** because GitHub-hosted runners cannot access a cluster running on your local machine.

### One-time local setup

1. Install and start [Docker Desktop](https://www.docker.com/products/docker-desktop/).
2. Install Kind and kubectl:

   ```bash
   brew install kind kubectl
   ```

3. In the repository on GitHub, open **Settings → Actions → Runners → New self-hosted runner**, follow the macOS instructions, and leave the runner online. Ensure the runner has the `self-hosted` and `macOS` labels.
4. In **Settings → Secrets and variables → Actions**, add:
   - `OPENAI_API_KEY` (required)
   - `TAVILY_API_KEY` (optional)
   - `SERPER_API_KEY` (optional)

Only use a self-hosted runner with workflows from a repository you trust; a workflow running on it can access the local machine and configured repository secrets.

### Deploy

Push to `main`, or go to **Actions → Deploy to local Kind cluster → Run workflow**. The workflow runs the unit tests, creates a Kind cluster if one does not exist, builds and loads the application image, creates the local persistent volume and Kubernetes secret, deploys the app, and waits for the rollout.

Open <http://localhost:8080>. The SQLite account database, saved briefing archive, and latest report are stored on a Kubernetes persistent volume under `/app/persist`.

Useful local commands:

```bash
kubectl get pods,services,persistentvolumeclaims -n news-agent
kubectl logs -f deployment/news-agent -n news-agent
kubectl config use-context kind-news-agent
```

The PVC survives pod restarts and redeployments, but deleting the Kind cluster also deletes its local persistent volume and data. Back up the data before removing the cluster.

## Running the Application

### Browser UI

```bash
PYTHONPATH=src .venv/bin/python -m news_agent.ui
```

Open <http://127.0.0.1:8000>.

Create an account from the signup page, then use your username and password to log in.
Accounts are stored in the local SQLite file `data/news_agent.db` (created automatically
when the UI starts). The app stores each account's username, email, password salt, and
password hash. Passwords are never stored as plaintext: they are hashed with a unique
random salt using PBKDF2-HMAC-SHA256 (200,000 iterations). There are no separate
database username/password credentials; SQLite accesses this local file directly.
The `data/` directory is excluded from Git.

You can also run the installed UI script:

```bash
news_agent_ui
```

### Command Line

```bash
UV_NO_EDITABLE=1 crewai run
```

Enter a topic when prompted. The report will be written to `notes.md`.

## Testing

Run the unit test suite:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

The tests cover:

- Search-result formatting and source attribution
- DuckDuckGo fallback parsing
- Missing required report sections
- Mermaid label quoting
- Outer Markdown fence cleanup
- Account creation, duplicate usernames, password verification, and password storage

## Output

The project produces:

- `notes.md`: the most recently generated briefing
- `saved_briefings/*.md`: archived Markdown briefings
- `saved_briefings/index.json`: metadata for saved reports
- `data/news_agent.db`: local SQLite account database (Git-ignored; contains account details and password hashes)

Mermaid rendering in the browser loads Mermaid.js from a CDN; an internet connection is required for diagram rendering.

## Known Limitations

- Intended for local/prototyping use
- Demo authentication is not suitable for production
- Search quality depends on available providers and current web results
- AI-generated reports should be reviewed for accuracy and may contain uncertain or conflicting information

## Acknowledgments

Built with [CrewAI](https://www.crewai.com/) and inspired by the CrewAI multi-agent project pattern.
