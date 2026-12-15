# OpenSource Issue Intelligence (OSII)

[![OSII CI](https://github.com/asutoshbishal-spec/OpenSource-Issue-Intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/asutoshbishal-spec/OpenSource-Issue-Intelligence/actions/workflows/ci.yml)

A Streamlit application for analyzing GitHub repository issues using transparent classification, priority scoring, and duplicate detection.

## Features

- **Issue Classification**: Categorize issues into bug, feature, documentation, question, or other using transparent keyword matching.
- **Priority Scoring**: Calculate explainable priority scores (0-100) based on labels, category, community activity, and issue age.
- **Duplicate Detection**: Identify potential duplicate issues using TF-IDF cosine similarity for human review.
- **Repository Insights**: View summary statistics, category distribution, priority distribution, and top contributors.
- **Local Storage**: Persist analyzed issues in SQLite for later review without re-fetching from GitHub.
- **No API Key Required**: Works with public GitHub repositories without authentication (optional token for higher rate limits).

## Installation

### Prerequisites

- Python 3.10 or higher
- Windows PowerShell (or any terminal)

### Setup

1. Clone or download this repository:
```powershell
cd "D:\Traning\Dec-10\OpenSource Issue Intelligence"
```

2. Create a virtual environment:
```powershell
python -m venv .venv
```

3. Activate the virtual environment:
```powershell
.venv\Scripts\Activate.ps1
```

4. Install dependencies:
```powershell
pip install -r requirements.txt
```

## Configuration

### Optional: GitHub Token (PowerShell)

The application reads `GITHUB_TOKEN` from the process environment with
`os.getenv`; it does not load a generic `.env` file. To provide a token for
the current PowerShell session, set the variable before starting Streamlit:

```powershell
$env:GITHUB_TOKEN = "your_github_token_here"
streamlit run app.py
```

This setting applies only to the current PowerShell session. A token is
optional for public repositories and only increases GitHub API rate limits.

## Usage

### Running the Application

Start the Streamlit application:
```powershell
streamlit run app.py
```

The application will open in your default web browser at `http://localhost:8501`.

### Analyzing a Repository

1. Enter a GitHub repository in the sidebar (e.g., `psf/requests` or `https://github.com/psf/requests`).
2. Adjust the maximum pages to fetch (each page contains up to 100 issues).
3. Click "Fetch and Analyze".
4. View the analysis results including:
   - Summary metrics (total issues, priority breakdown)
   - Category and priority distribution charts
   - Issue explorer with search and filtering
   - Potential duplicate candidates
   - Repository insights (top contributors, average comments/reactions)

### Loading Saved Analysis

The application automatically saves analyzed issues to a local SQLite database (`data/osii.db`). You can:

- Select a repository from the dropdown to load previously saved analysis
- Manually enter a repository name to load saved issues
- Delete a repository's saved data from the database

### Downloading Results

Click "Download filtered issues as CSV" to export the currently filtered issue list.

## Testing

Run the test suite:
```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

Run syntax compilation check:
```powershell
.venv\Scripts\python.exe -m compileall -q app.py src tests
```

## Project Structure

```
OpenSource Issue Intelligence/
â”œâ”€â”€ app.py                 # Streamlit application
â”œâ”€â”€ requirements.txt       # Python dependencies
â”œâ”€â”€ .env.example          # Environment variable template
â”œâ”€â”€ .gitignore           # Git ignore patterns
â”œâ”€â”€ README.md            # This file
â”œâ”€â”€ data/
â”‚   â”œâ”€â”€ .gitkeep         # Keeps data directory in git
â”‚   â””â”€â”€ osii.db          # SQLite database (created on first run)
â”œâ”€â”€ src/
â”‚   â””â”€â”€ osii/
â”‚       â”œâ”€â”€ __init__.py  # Package initialization
â”‚       â”œâ”€â”€ analyzer.py  # Main analysis orchestration
â”‚       â”œâ”€â”€ classifier.py # Issue classification
â”‚       â”œâ”€â”€ duplicate_detector.py # Duplicate detection
â”‚       â”œâ”€â”€ github_client.py # GitHub API client
â”‚       â”œâ”€â”€ models.py    # Data models
â”‚       â”œâ”€â”€ prioritizer.py # Priority scoring
â”‚       â””â”€â”€ storage.py   # SQLite persistence
â””â”€â”€ tests/
    â”œâ”€â”€ test_analyzer.py
    â”œâ”€â”€ test_classifier.py
    â”œâ”€â”€ test_duplicate_detector.py
    â”œâ”€â”€ test_github_client.py
    â”œâ”€â”€ test_models.py
    â”œâ”€â”€ test_prioritizer.py
    â””â”€â”€ test_storage.py
```

## How It Works

### Classification

Issues are classified using transparent keyword matching:
- **Bug**: error, exception, crash, broken, fails, regression, etc.
- **Feature**: feature, enhancement, implement, add support, request, etc.
- **Documentation**: documentation, docs, readme, typo, tutorial, guide, etc.
- **Question**: question, how to, help, why does, clarification, etc.
- **Other**: No matching keywords

### Priority Scoring

Priority scores (0-100) are calculated based on:
- **Label signals**: critical/blocker/p0 (+45), high/p1 (+30), medium/p2 (+15), bug (+15)
- **Category signals**: bug (+15), feature (+8), documentation (+4), question (+3)
- **Community activity**: comments (up to +10), reactions (up to +10)
- **Age**: older unresolved issues receive a modest increase (up to +10)

Priority levels:
- **Critical**: 70+
- **High**: 45-69
- **Medium**: 20-44
- **Low**: 0-19

### Duplicate Detection

Issues are compared using TF-IDF (Term Frequency-Inverse Document Frequency) and cosine similarity. Pairs with similarity >= 0.35 are flagged as potential duplicates for human review. No issues are automatically closed.

## Limitations

- Rate-limited by GitHub's API (60 requests/hour unauthenticated, 5000/hour with token)
- Only analyzes open issues (excludes pull requests)
- Maximum 10 pages (1000 issues) per analysis to avoid excessive API usage
- Classification is keyword-based and may miss nuanced categorization
- Duplicate detection is heuristic-based and requires manual review
- Does not analyze issue comments or attachments

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.

## Contributing

This is a standalone project. For issues or improvements, please modify the code locally and run tests to verify changes.

## Dashboard Gallery

### 1. Dashboard Overview
![OSII Dashboard Overview](docs/images/screenshots/01-dashboard-overview.png)

### 2. Repository Statistics
![Repository Statistics](docs/images/screenshots/02-repository-statistics.png)

### 3. Issue Analytics
![Issue Analytics](docs/images/screenshots/03-issue-analytics.png)

### 4. Issue Explorer
![Issue Explorer](docs/images/screenshots/04-issue-explorer.png)
