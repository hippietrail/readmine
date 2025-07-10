# ReadMine

A Python tool to fetch and analyze trending GitHub repositories.

## Features

- Fetch trending repositories from GitHub
- Filter by programming language
- View repository details including stars, forks, and description
- Simple command-line interface

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/readmine.git
   cd readmine
   ```

2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```

3. Install the package in development mode:
   ```bash
   pip install -e .
   ```

## Usage

### Command Line

```bash
# Show help
readmine --help

# Get trending Python repositories
readmine --language python

# Get trending repositories for a specific time period
readmine --language javascript --since weekly
```

### Python API

```python
from readmine.readmine import GitHubTrendingScraper

# Create a scraper instance
scraper = GitHubTrendingScraper()

# Get trending Python repositories
repos = scraper.get_trending_repos(language="python")

# Print repository details
for repo in repos[:5]:
    print(f"{repo.rank}. {repo.username}/{repo.repo_name}")
    print(f"   {repo.description}")
    print(f"   Stars: {repo.stars} | Forks: {repo.forks}")
    print()
```

## Available Options

- `--language`: Filter by programming language (e.g., python, javascript)
- `--since`: Time range (daily, weekly, monthly) - defaults to daily
- `--limit`: Number of repositories to show - defaults to 10

## Requirements

- Python 3.7+
- requests
- beautifulsoup4
- lxml

## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.