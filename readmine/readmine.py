"""
GitHub Trending Scraper

This module provides functionality to scrape trending repositories from GitHub.
It uses requests to fetch the webpage and BeautifulSoup to parse the HTML content.
"""

# Standard library imports
from typing import List, Optional, Tuple
from dataclasses import dataclass
import os
import sys
import re
from datetime import datetime, timedelta
import argparse

# Third-party imports
import requests
from bs4 import BeautifulSoup

# ANSI colour codes for terminal output
class Colours:
    # Text styles
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    ITALIC = '\033[3m'
    UNDERLINE = '\033[4m'
    
    # Text colours
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    
    # Bright text colours
    BRIGHT_BLACK = '\033[90m'  # Grey
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    BRIGHT_WHITE = '\033[97m'
    
    # Background colours
    BG_BLACK = '\033[40m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'
    BG_BLUE = '\033[44m'
    BG_MAGENTA = '\033[45m'
    BG_CYAN = '\033[46m'
    BG_WHITE = '\033[47m'

# Define a data class to store repository information
# This makes the code more organized and type-safe
@dataclass
class TrendingRepo:
    """
    Data class to store information about a trending repository.
    
    Attributes:
        rank: The ranking position of the repository
        username: GitHub username of the repository owner
        repo_name: Name of the repository
        url: Full URL to the repository
        description: Repository description
        language: Primary programming language used
        stars_total: Number of stars the repository has
        forks: Number of forks the repository has
        stars_this_period: Number of stars gained in the current time period
    """
    rank: int
    username: str
    repo_name: str
    url: str
    description: str
    language: str
    stars_total: str
    forks: str
    stars_this_period: str

class GitHubTrendingScraper:
    """
    A scraper for GitHub's trending repositories page.
    
    This class handles:
    - Making HTTP requests to GitHub
    - Parsing the HTML response
    - Extracting repository information
    - Providing a clean API to access the data
    """
    
    # Base URL for GitHub and the trending page endpoint
    BASE_URL = "https://github.com"
    TRENDING_URL = f"{BASE_URL}/trending"
    
    def __init__(self):
        """Initialize the scraper with a session and headers to mimic a browser."""
        # Create a session to reuse the TCP connection
        self.session = requests.Session()
        
        # Set headers to mimic a browser request
        # This helps avoid being blocked by GitHub
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def _get_page(self, url: str) -> Optional[str]:
        """
        Fetch the content of a web page.
        
        Args:
            url: The URL to fetch
            
        Returns:
            The page content as a string if successful, None otherwise
        """
        try:
            # Make the HTTP GET request with a timeout to avoid hanging
            response = self.session.get(url, timeout=10)
            
            # Raise an exception for HTTP errors (4xx, 5xx)
            response.raise_for_status()
            
            # Return the page content
            return response.text
            
        except requests.RequestException as e:
            # Handle any request-related errors
            print(f"Error fetching {url}: {e}")
            return None
    
    def _parse_repo_card(self, card, rank: int) -> Optional[TrendingRepo]:
        """
        Parse a single repository card from the trending page.
        
        Args:
            card: BeautifulSoup element containing the repository card
            rank: The ranking position of the repository
            
        Returns:
            A TrendingRepo object if parsing is successful, None otherwise
        """
        try:
            # Extract repository name and URL from the card
            link = card.select_one('h2 a')
            if not link:
                return None
                
            # Get the full repository name (username/repo)
            full_name = link.get('href').strip('/')
            username, repo_name = full_name.split('/')
            
            # Extract the repository description
            description_elem = card.select_one('p')
            description = description_elem.get_text(strip=True) if description_elem else ""
            
            # Extract the primary programming language
            language_elem = card.select_one('[itemprop="programmingLanguage"]')
            language = language_elem.get_text(strip=True) if language_elem else "Unknown"
            
            # Extract the number of stars
            stars_elem = card.select_one('[href*="stargazers"]')
            stars = stars_elem.get_text(strip=True) if stars_elem else "0"
            
            # Extract the number of forks
            forks_elem = card.select_one('[href*="forks"]')
            forks = forks_elem.get_text(strip=True) if forks_elem else "0"
            
            # Extract the number of stars gained today
            stars_this_period_elem = card.select_one('span.d-inline-block.float-sm-right')
            stars_this_period = stars_this_period_elem.get_text(strip=True) if stars_this_period_elem else "0"
            
            # Create and return a new TrendingRepo object with the extracted data
            return TrendingRepo(
                rank=rank,
                username=username,
                repo_name=repo_name,
                url=f"{self.BASE_URL}/{full_name}",
                description=description,
                language=language,
                stars_total=stars,
                forks=forks,
                stars_this_period=stars_this_period
            )
            
        except Exception as e:
            # Log any parsing errors and continue
            print(f"Error parsing repo card: {e}")
            return None
    
    def get_trending_repos(self, since: str = "daily") -> List[TrendingRepo]:
        """
        Fetch trending repositories from GitHub.
        
        Args:
            since: Time range ('daily', 'weekly', 'monthly')
            
        Returns:
            A list of TrendingRepo objects containing repository information
        """
        # Build the URL based on the provided parameters
        # Format: https://github.com/trending?since={since}
        url = f"{self.TRENDING_URL}?since={since}"
        
        # Fetch the trending page
        html = self._get_page(url)
        if not html:
            return []
        
        # Parse the HTML with BeautifulSoup
        # 'lxml' is the parser being used (faster than the default 'html.parser')
        soup = BeautifulSoup(html, 'lxml')
        
        # Find all repository cards on the page
        # Each repository is in an <article> element with class 'Box-row'
        repo_cards = soup.select('article.Box-row')
        
        # Parse each repository card
        trending_repos = []
        for i, card in enumerate(repo_cards, 1):
            repo = self._parse_repo_card(card, i)
            if repo:
                trending_repos.append(repo)
        
        return trending_repos

def get_time_abbreviation(time_period: str) -> str:
    """Convert time period to single-letter abbreviation."""
    return {
        'daily': 'd',
        'weekly': 'w',
        'monthly': 'm'
    }.get(time_period, time_period)

def check_local_readme_cache(username: str, repo_name: str) -> tuple[bool, str]:
    """
    Check if we have a local copy of the README for this repository.
    Returns a tuple of (exists, extension) where extension is either 'md' or 'rst' if found, or '' if not found.
    """
    SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for ext in ['md', 'rst']:
        readme_path = os.path.join(SCRIPT_DIR, 'readmes', f"{username}_{repo_name}.{ext}")
        if os.path.exists(readme_path) and os.path.getsize(readme_path) > 0:
            return True, ext
    return False, ''

def get_readme_mtime(username: str, repo_name: str) -> str:
    """
    Get the last modified time of the README file for a repository.
    Returns an empty string if no README is found.
    """
    SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for ext in ['md', 'rst']:
        readme_path = os.path.join(SCRIPT_DIR, 'readmes', f"{username}_{repo_name}.{ext}")
        if os.path.exists(readme_path):
            mtime = os.path.getmtime(readme_path)
            return datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M')
    return ""

def check_remote_readme_exists(username: str, repo_name: str, verbose: bool = False) -> tuple[bool, str, str]:
    """
    Check if a README exists in the remote repository.
    Returns a tuple of (exists, extension, failure_reason) where:
    - exists: bool indicating if README was found
    - extension: 'md' or 'rst' if found, empty string otherwise
    - failure_reason: 'no_branch' if no main/master branch found, 
                     'no_readme' if branch exists but no README found
    """
    branches = ['main', 'master', 'gh-pages']
    paths = [
        'README.md', 'readme.md', 'docs/README.md', 'docs/readme.md',
        'README.rst', 'readme.rst', 'docs/README.rst', 'docs/readme.rst'
    ]
    
    # First check if any branch exists
    api_url = f"https://api.github.com/repos/{username}/{repo_name}/branches"
    try:
        response = requests.get(api_url, timeout=5)
        if response.status_code == 404:
            if verbose:
                print(f"No branches found for {username}/{repo_name}", file=sys.stderr)
            return False, '', 'no_branch'
        
        # If we can access branches, check for main/master
        if response.status_code == 200:
            branch_names = [b['name'] for b in response.json()]
            if not any(branch in branch_names for branch in ['main', 'master']):
                if verbose:
                    print(f"No main/master branch found for {username}/{repo_name}", file=sys.stderr)
                return False, '', 'no_branch'
    except (requests.RequestException, requests.exceptions.ConnectionError) as e:
        if verbose:
            print(f"Error checking branches for {username}/{repo_name}: {e}", file=sys.stderr)
        # Continue with default branches if we can't check
    
    # Rest of the function remains the same...
    for ext in ['md', 'rst']:
        for branch in branches:
            url = f"https://raw.githubusercontent.com/{username}/{repo_name}/{branch}/README.{ext}"
            try:
                response = requests.head(url, timeout=5, allow_redirects=True)
                if response.status_code == 200:
                    return True, ext, ''
            except (requests.RequestException, requests.exceptions.ConnectionError) as e:
                if verbose:
                    print(f"Error checking {url}: {e}", file=sys.stderr)
                continue
                
        for path in paths:
            for branch in branches:
                url = f"https://raw.githubusercontent.com/{username}/{repo_name}/{branch}/{path}"
                try:
                    response = requests.head(url, timeout=5, allow_redirects=True)
                    if response.status_code == 200:
                        return True, ext, ''
                except (requests.RequestException, requests.exceptions.ConnectionError) as e:
                    if verbose:
                        print(f"Error checking {url}: {e}", file=sys.stderr)
                    continue
    
    if verbose:
        print(f"No README found in any standard location for {username}/{repo_name}", file=sys.stderr)
    return False, '', 'no_readme'

def fetch_github_readme(username: str, repo_name: str, ext: str, verbose: bool = False) -> Optional[str]:
    """
    Fetch the README from GitHub for a repository with the specified extension.
    """
    branches = ['main', 'master', 'gh-pages']
    paths = [
        f'README.{ext}', f'readme.{ext}', 
        f'docs/README.{ext}', f'docs/readme.{ext}'
    ]
    
    for branch in branches:
        url = f"https://raw.githubusercontent.com/{username}/{repo_name}/{branch}/README.{ext}"
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200 and response.text.strip():
                return response.text
        except (requests.RequestException, requests.exceptions.ConnectionError) as e:
            if verbose:
                print(f"Error fetching {url}: {e}", file=sys.stderr)
            continue
            
    for path in paths:
        for branch in branches:
            url = f"https://raw.githubusercontent.com/{username}/{repo_name}/{branch}/{path}"
            try:
                response = requests.get(url, timeout=10)
                if response.status_code == 200 and response.text.strip():
                    return response.text
            except (requests.RequestException, requests.exceptions.ConnectionError) as e:
                if verbose:
                    print(f"Error fetching {url}: {e}", file=sys.stderr)
                continue
    
    if verbose:
        print(f"Could not find README.{ext} in any standard location for {username}/{repo_name}", file=sys.stderr)
    return None

def save_readme(username: str, repo_name: str, content: str, ext: str) -> None:
    """
    Save the README content to a file with the specified extension.
    """
    SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(SCRIPT_DIR, 'readmes'), exist_ok=True)
    readme_path = os.path.join(SCRIPT_DIR, 'readmes', f"{username}_{repo_name}.{ext}")
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(content)

def ensure_readme_fetched(username: str, repo_name: str, verbose: bool = False) -> bool:
    """
    Check if we have a README in the local cache, and if not, try to fetch and save it.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        
    Returns:
        bool: True if we have a README (either existing or newly fetched), False otherwise
    """
    if check_local_readme_cache(username, repo_name):
        return True
    
    # Try to fetch the README from the remote repository
    has_remote_readme, ext, _ = check_remote_readme_exists(username, repo_name, verbose)
    if has_remote_readme:
        readme_content = fetch_github_readme(username, repo_name, ext, verbose)
        if readme_content:
            save_readme(username, repo_name, readme_content, ext)
            return True
    
    return False

def print_trending_repos(since: str, repos: List[TrendingRepo], repos_in_previous_periods: set, verbose: bool = False) -> Tuple[set, int, int]:
    """
    Print trending repositories with colour-coded output.
    
    Args:
        since: Time period ('daily', 'weekly', 'monthly')
        repos: List of TrendingRepo objects
        repos_in_previous_periods: Set of (username, repo_name) tuples seen in previous time periods
        
    Returns:
        Tuple of (updated_repos_set, new_readmes_downloaded, readme_failures)
    """
    new_repos = 0
    downloaded = 0
    readme_failures = 0
    time_abbr = get_time_abbreviation(since)
    max_rank_width = len(str(len(repos)))

    for repo in repos:
        repo_id = (repo.username, repo.repo_name)
        is_new_in_this_run = repo_id not in repos_in_previous_periods
        repos_in_previous_periods.add(repo_id)

        has_local_readme, readme_ext = check_local_readme_cache(repo.username, repo.repo_name)
        readme_time = get_readme_mtime(repo.username, repo.repo_name) if has_local_readme else ""

        has_remote_readme = has_local_readme
        failure_reason = ''
        if is_new_in_this_run and not has_local_readme:
            has_remote_readme, readme_ext, failure_reason = check_remote_readme_exists(repo.username, repo.repo_name, verbose)
            if has_remote_readme:
                readme_content = fetch_github_readme(repo.username, repo.repo_name, readme_ext, verbose)
                if readme_content:
                    save_readme(repo.username, repo.repo_name, readme_content, readme_ext)
                    readme_time = get_readme_mtime(repo.username, repo.repo_name)
                    downloaded += 1
                else:
                    has_remote_readme = False
                    failure_reason = 'no_readme'
                    readme_failures += 1
            else:
                readme_failures += 1

        rank_str = f"{repo.rank:>{max_rank_width}}"
        
        # Set up display based on README status
        if has_remote_readme or has_local_readme:
            ext_display = f"{readme_ext.upper()}".ljust(3)
        else:
            # Different colours for different failure modes
            if failure_reason == 'no_branch':
                ext_display = f"{Colours.BRIGHT_RED} R {Colours.RESET}"  # No main/master branch
            else:
                ext_display = f"{Colours.BRIGHT_MAGENTA} R {Colours.RESET}"  # Branch exists but no README

        if is_new_in_this_run:
            new_repos += 1
            prefix = f"{Colours.BRIGHT_GREEN}●{Colours.RESET}"
            is_recent = False
            if readme_time:
                from datetime import datetime, timedelta
                file_time = datetime.strptime(readme_time, '%Y-%m-%d %H:%M')
                is_recent = (datetime.now() - file_time) < timedelta(hours=24)
            emoji = "🔥" if is_recent else "💨"
            title_style = f"{Colours.BRIGHT_WHITE}"
            url_style = f"{Colours.BRIGHT_BLUE}"
            meta_style = f"{Colours.BRIGHT_WHITE}"
        else:
            prefix = f"{Colours.BRIGHT_BLACK}●{Colours.RESET}"
            emoji = "💨"
            title_style = f"{Colours.DIM}{Colours.WHITE}"
            url_style = f"{Colours.DIM}{Colours.BRIGHT_BLACK}"
            meta_style = f"{Colours.DIM}{Colours.BRIGHT_BLACK}"

        time_str = f" {Colours.DIM}{readme_time}{Colours.RESET}" if readme_time else " " * 17
        reset = Colours.RESET
        
        # Print the repository line with consistent spacing
        print(f"{prefix} {emoji} {title_style}{time_abbr}#{rank_str}{time_str} {ext_display} {url_style}{repo.username}/{repo.repo_name}{reset}")
    
    # Summary with colour
    total_repos = len(repos)
    summary_style = f"{Colours.BRIGHT_GREEN}{Colours.BOLD}" if new_repos > 0 else f"{Colours.BRIGHT_YELLOW}"
    
    readme_summary = ""
    if readme_failures > 0:
        readme_summary = f" {Colours.RED}({readme_failures} missing READMEs){Colours.RESET}"

    print(f"{summary_style}{new_repos}/{total_repos} unique {since} trending repos.{readme_summary}{Colours.RESET}")
    return repos_in_previous_periods, downloaded, readme_failures

def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Check GitHub trending repositories.')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose output')
    return parser.parse_args()

def main():
    args = parse_args()
    
    # Enable ANSI colour support on Windows
    if os.name == 'nt':
        os.system('color')
    
    # Create a scraper instance
    scraper = GitHubTrendingScraper()
    
    # Set to store repository IDs as (username, repo_name) tuples that we've seen in previous time periods
    repos_in_previous_periods = set()
    
    # Get all trending repositories in order: monthly, weekly, daily
    total_downloaded = 0
    total_failures = 0  # Track total README failures across all time periods
    
    for since in ["monthly", "weekly", "daily"]:
        time_abbr = get_time_abbreviation(since)
        print(f"\n{Colours.BRIGHT_WHITE}=== Checking {since} trending ==={Colours.RESET}")
        repos = scraper.get_trending_repos(since=since)
        repos_in_previous_periods, downloaded, failures = print_trending_repos(since, repos, repos_in_previous_periods, args.verbose)
        total_downloaded += downloaded
        total_failures += failures  # Accumulate failures across all time periods
    
    # Print final summary
    print(f"{Colours.BRIGHT_CYAN}{len(repos_in_previous_periods)} unique trending repos. {total_downloaded} new READMEs downloaded. {Colours.RED}{total_failures} missing READMEs{Colours.RESET}")

if __name__ == "__main__":
    main()
