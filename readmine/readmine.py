"""
GitHub Trending Scraper

This module provides functionality to scrape trending repositories from GitHub.
It uses requests to fetch the webpage and BeautifulSoup to parse the HTML content.

WARNING: This module should only use web scraping techniques to access GitHub.
         Direct GitHub API calls are NOT ALLOWED as they are subject to rate limits.
         Any API calls found should be replaced with web scraping alternatives.
"""

# 1. Standard library imports
from typing import List, Optional, Tuple
from dataclasses import dataclass
import os
import sys
import re
from datetime import datetime, timedelta
import argparse

# 2. Third-party imports
import requests
from bs4 import BeautifulSoup

# 3. Constants and Configuration
class Colours:
    """ANSI colour codes for terminal output."""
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

# 4. Data Structures
@dataclass
class TrendingRepo:
    """Data class to store information about a trending repository."""
    rank: int
    username: str
    repo_name: str
    url: str
    description: str
    language: str
    stars_total: str
    forks: str
    stars_this_period: str

# 5. Core Scraper Class
class GitHubTrendingScraper:
    """
    A scraper for GitHub's trending repositories page.
    
    WARNING: This class should only use web scraping techniques to access GitHub.
             Direct GitHub API calls are NOT ALLOWED as they are subject to rate limits.
    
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
    
    def get_trending_repos_in_timeframe(self, timeframe: str = "daily", verbose: bool = False) -> List[TrendingRepo]:
        if verbose:
            print(f"[VERBOSE] Inside get_trending_repos(timeframe={timeframe})")
        """
        Fetch trending repositories from GitHub.
        
        Args:
            timeframe: Time range for trending ('daily', 'weekly', 'monthly')
            
        Returns:
            A list of TrendingRepo objects containing repository information
        """
        # Build the URL based on the provided parameters
        # Format: https://github.com/trending?since={timeframe}
        # Note: The GitHub API uses 'since' parameter but we expose it as 'timeframe' for clarity
        url = f"{self.TRENDING_URL}?since={timeframe}"
        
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

# 6. README Handling Functions
def check_local_readme_cache(username: str, repo_name: str) -> tuple[bool, str]:
    """
    Check if we have a local copy of the README for this repository.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        
    Returns:
        A tuple of (exists, ext) where exists is a boolean indicating if the file exists
        and ext is the file extension if found, or empty string if not found.
    """
    SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for ext in ['md', 'MD', 'rst', 'RST', 'adoc', 'ADOC']:
        readme_path = os.path.join(SCRIPT_DIR, 'readmes', f"{username}_{repo_name}.{ext}")
        if os.path.exists(readme_path) and os.path.getsize(readme_path) > 0:
            return True, ext
    return False, ''

def get_readme_mtime(username: str, repo_name: str) -> str:
    """
    Get the last modified time of the README file for a repository.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        
    Returns:
        Formatted datetime string if README exists, empty string otherwise
    """
    SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for ext in ['md', 'MD', 'rst', 'RST', 'adoc', 'ADOC']:
        readme_path = os.path.join(SCRIPT_DIR, 'readmes', f"{username}_{repo_name}.{ext}")
        if os.path.exists(readme_path):
            mtime = os.path.getmtime(readme_path)
            return datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M')
    return ""

def check_remote_readme_exists(username: str, repo_name: str, verbose: bool = False) -> tuple[
    bool, # README exists
    str, # branch
    str, # location
    str, # case
    str, # extension
    ]:
    """
    Check if a README exists in the remote repository using web scraping only.
    
    WARNING: This function must not use GitHub API. It should only use web scraping
             to avoid rate limits and API restrictions.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        verbose: Whether to print debug information
        
    Returns:
        A tuple of (exists, extension, location, case, branch) where:
        - exists: bool indicating if README was found
        - branch: name of the branch where README was found, empty string otherwise
        - location: 'root' or 'docs' if found, empty string otherwise
        - case: 'upper' or 'lower' if found, empty string otherwise
        - extension: 'md', 'rst', or 'adoc' if found, empty string otherwise
    """
    # Using web scraping to check for branches by trying the raw content URL
    # This avoids using the GitHub API
    branches = ['main', 'master', 'develop', 'current', 'gh-pages']
    paths = [
        ('README.{ext}', 'root', 'upper'),
        ('readme.{ext}', 'root', 'lower'),
        ('docs/README.{ext}', 'docs', 'upper'),
        ('docs/readme.{ext}', 'docs', 'lower'),
        ('.github/README.{ext}', '.github', 'upper'),
        ('.github/readme.{ext}', '.github', 'lower'),
    ]
    
    # Instead of using the API to check branches, we'll try the most common branch names
    # and let the subsequent HEAD requests fail naturally if the branch doesn't exist
    for ext in ['md', 'MD', 'rst', 'RST', 'adoc', 'ADOC']:
        if verbose:
            print(f"[VERBOSE] ... extension: {ext}", file=sys.stderr)
        for path_template, location, case in paths:
            if verbose:
                print(f"[VERBOSE] ... path: {path_template}", file=sys.stderr)
            for branch in branches:
                if verbose:
                    print(f"[VERBOSE] ... branch: {branch}", file=sys.stderr)
                path = path_template.format(ext=ext)
                # Construct the correct raw GitHub URL
                # GitHub seems to change the way the raw URL is built semi-regularly
                url = f"https://raw.githubusercontent.com/{username}/{repo_name}/{branch}/{path}"
                
                # if verbose:
                #     print(f"[VERBOSE] Checking URL: {url}", file=sys.stderr)
                try:
                    response = requests.head(url, timeout=5, allow_redirects=True)
                    if verbose:
                        print(f"[VERBOSE] Status code:  {url}: {response.status_code}", file=sys.stderr)
                    if response.status_code == 200:
                        if verbose:
                            print(f"[VERBOSE] Found README at {url}", file=sys.stderr)
                        return True, branch, location, case, ext
                except (requests.RequestException, requests.exceptions.ConnectionError) as e:
                    if verbose:
                        print(f"[VERBOSE] Error checking {url}: {e}", file=sys.stderr)
                    # continue
            if verbose:
                print(f"[VERBOSE] ... end of branch: {branch}", file=sys.stderr)
        if verbose:
            print(f"[VERBOSE] ... end of path: {path_template}", file=sys.stderr)
    if verbose:
        print(f"[VERBOSE] ... end of extension: {ext}", file=sys.stderr)
    
    if verbose:
        print(f"No README found in any standard location for {username}/{repo_name}", file=sys.stderr)
    return False, '', '', '', ''

def fetch_github_readme(username: str, repo_name: str, branch: str, location: str, case: str, ext: str, verbose: bool = False) -> Optional[str]:
    """
    Fetch README content using web scraping only.
    
    WARNING: This function must not use GitHub API. It should only use web scraping
             to avoid rate limits and API restrictions.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        ext: README file extension ('md', 'rst', or 'adoc')
        location: README location ('root', 'docs', or '.github')
        case: README filename case ('upper' or 'lower')
        verbose: Whether to print debug information
        
    Returns:
        The content of the README if found, None otherwise
    """
    # Construct the correct filename based on the case we found
    readme_filename = f"README.{ext}" if case == 'upper' else f"readme.{ext}"
    
    # Determine the path based on location
    if location == 'root':
        path = readme_filename
    else:
        path = f"{location}/{readme_filename}"
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    })
    
    # GitHub raw content URL format changed semi-regularly
    url = f"https://raw.githubusercontent.com/{username}/{repo_name}/{branch}/{path}"

    if verbose:
        print(f"[VERBOSE] Trying to fetch README from: {url}", file=sys.stderr)
    
    try:
        response = session.get(url, timeout=10)
        if response.status_code == 200:
            if verbose:
                print(f"[VERBOSE] Successfully fetched README from {url}", file=sys.stderr)
            return response.text
        # elif verbose:
        #     print(f"[VERBOSE] Failed to fetch README from: {url}: Status {response.status_code}", file=sys.stderr)
    except (requests.RequestException, requests.exceptions.ConnectionError) as e:
            if verbose:
                print(f"[VERBOSE] Error fetching {url}: {e}", file=sys.stderr)
            # continue
    
    if verbose:
        print(f"[VERBOSE] Could not fetch README for {username}/{repo_name} from any branch", file=sys.stderr)
    return None

def save_readme(username: str, repo_name: str, content: str, ext: str) -> None:
    """
    Save the README content to a file.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        content: README content to save
        ext: File extension ('md', 'rst', or 'adoc')
    """
    SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(SCRIPT_DIR, 'readmes'), exist_ok=True)
    readme_path = os.path.join(SCRIPT_DIR, 'readmes', f"{username}_{repo_name}.{ext}")
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(content)

def ensure_readme_fetched(username: str, repo_name: str, verbose: bool = False) -> bool:
    if verbose:
        print(f"[VERBOSE] Ensuring README for {username}/{repo_name}", file=sys.stderr)
    """
    Check if we have a README in the local cache, and if not, try to fetch and save it.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        verbose: Whether to print debug information
        
    Returns:
        bool: True if we have a README (either existing or newly fetched), False otherwise
    """
    # Check if we already have a local copy
    if check_local_readme_cache(username, repo_name):
        return True
    
    # Try to fetch from remote
    if verbose:
        print(f"[VERBOSE] Checking remote README for {username}/{repo_name}", file=sys.stderr)
    has_remote_readme, branch, location, case, ext = check_remote_readme_exists(username, repo_name, verbose)
    
    if has_remote_readme:
        readme_content = fetch_github_readme(username, repo_name, branch, location, case, ext, verbose)
        if readme_content:
            save_readme(username, repo_name, readme_content, ext)
            return True
    
    return False

# 7. Display and Output Functions
def get_time_abbreviation(time_period: str) -> str:
    """
    Convert a time period to its single-letter abbreviation.
    
    Args:
        time_period: One of 'daily', 'weekly', 'monthly'
        
    Returns:
        Single character abbreviation ('d', 'w', 'm') or the input if not recognized
    """
    return {
        'daily': 'd',
        'weekly': 'w',
        'monthly': 'm'
    }.get(time_period, time_period)

def print_trending_repos(time_period: str, repositories: List[TrendingRepo], 
                        previously_seen_repos: set, verbose: bool = False) -> Tuple[set, int, int]:
    """
    Print trending repositories with colour-coded output.
    
    Args:
        time_period: Time period for trending ('daily', 'weekly', 'monthly')
        repositories: List of TrendingRepo objects to display
        previously_seen_repos: Set of (username, repo_name) tuples seen in previous periods
        verbose: Whether to print debug information
        
    Returns:
        A tuple containing:
        - Updated set of seen repository IDs
        - Number of new READMEs downloaded
        - Number of README fetch failures
    """
    new_repositories_count = 0
    downloaded_readmes_count = 0
    readme_fetch_failures = 0
    time_abbreviation = get_time_abbreviation(time_period)
    max_rank_digits = len(str(len(repositories)))
    
    # Stats for summary
    readme_location_stats = {
        'root_upper': 0, 
        'root_lower': 0, 
        'docs_upper': 0, 
        'docs_lower': 0
    }

    for repository in repositories:
        repository_identifier = (repository.username, repository.repo_name)
        is_new_repository = repository_identifier not in previously_seen_repos
        previously_seen_repos.add(repository_identifier)

        has_cached_readme, readme_extension = check_local_readme_cache(
            repository.username, 
            repository.repo_name
        )
        readme_modification_time = get_readme_mtime(
            repository.username, 
            repository.repo_name
        ) if has_cached_readme else ""
        
        readme_file_location = ''
        readme_filename_case = ''
        has_remote_readme = has_cached_readme
        readme_fetch_error = ''
        
        if is_new_repository and not has_cached_readme:
            # First try to find and fetch the README
            has_remote_readme, branch, location, case, ext = check_remote_readme_exists(
                repository.username, 
                repository.repo_name, 
                verbose
            )

            if has_remote_readme:
                readme_content = fetch_github_readme(
                    repository.username, 
                    repository.repo_name, 
                    branch, 
                    location, 
                    case, 
                    ext,
                    verbose
                )
                if readme_content:
                    save_readme(
                        repository.username, 
                        repository.repo_name, 
                        readme_content, 
                        ext
                    )
                    readme_modification_time = get_readme_mtime(
                        repository.username, 
                        repository.repo_name
                    )
                    downloaded_readmes_count += 1
                    
                    # Update location stats
                    if location and case:
                        stats_key = f"{location}_{case}"
                        if stats_key in readme_location_stats:
                            readme_location_stats[stats_key] += 1
                else:
                    has_remote_readme = False
                    readme_fetch_error = 'fetch_failed'
                    readme_fetch_failures += 1
            else:
                readme_fetch_error = 'not_found'
                readme_fetch_failures += 1
        elif has_cached_readme:
            # For cached READMEs, try to infer location/case from the file
            # This is just a best guess since we don't store this info
            readme_file_location = 'root'  # Default assumption
            readme_filename_case = 'upper'  # Default assumption

        rank_display = f"{repository.rank:>{max_rank_digits}}"
        
        # Set up display based on README status
        if has_remote_readme or has_cached_readme:
            extension_display = f"{readme_extension.upper()}".ljust(3)
            location_display = ''
            if readme_file_location and readme_filename_case:
                stats_key = f"{readme_file_location}_{readme_filename_case}"
                if stats_key in readme_location_stats:
                    location_display = f"[{readme_file_location[0]}/{readme_filename_case[0]}]"
                    if not is_new_repository:  # Only count non-new repos to avoid double-counting
                        readme_location_stats[stats_key] += 1
        else:
            extension_display = (
                f"{Colours.BRIGHT_RED} R {Colours.RESET}" 
                if readme_fetch_error == 'no_branch' 
                else f"{Colours.BRIGHT_MAGENTA} R {Colours.RESET}"
            )
            location_display = ''

        # Format the output line
        if is_new_repository:
            new_repositories_count += 1
            prefix = f"{Colours.BRIGHT_GREEN}●{Colours.RESET}"
            is_recent = False
            if readme_modification_time:
                try:
                    file_time = datetime.strptime(readme_modification_time, '%Y-%m-%d %H:%M')
                    is_recent = (datetime.now() - file_time) < timedelta(hours=24)
                except ValueError:
                    is_recent = False
            emoji = "🔥" if is_recent else "💨"
            title_style = f"{Colours.BRIGHT_WHITE}"
            url_style = f"{Colours.BRIGHT_BLUE}"
        else:
            prefix = f"{Colours.BRIGHT_BLACK}●{Colours.RESET}"
            emoji = "💨"
            title_style = f"{Colours.DIM}{Colours.WHITE}"
            url_style = f"{Colours.DIM}{Colours.BRIGHT_BLACK}"

        time_display = f" {Colours.DIM}{readme_modification_time}{Colours.RESET}" if readme_modification_time else ""
        
        # Print the repository line
        print(f"{prefix} {emoji} {time_abbreviation}#{rank_display}{time_display}  "
              f"{title_style}{repository.username}/{repository.repo_name}{Colours.RESET}  "
              f"{url_style}{repository.url}{Colours.RESET}")
        
        if repository.description:
            print(f"     {Colours.DIM}{repository.description}{Colours.RESET}")
        
        # Print README status
        if has_remote_readme or has_cached_readme:
            print(f"     {Colours.GREEN}✓{Colours.RESET} README.{readme_extension} {location_display}")
        elif readme_fetch_error == 'no_branch':
            print(f"     {Colours.RED}✗ No README found in any branch{Colours.RESET}")
        elif readme_fetch_error == 'not_found':
            print(f"     {Colours.YELLOW}✗ No README found{Colours.RESET}")
        elif readme_fetch_error == 'fetch_failed':
            print(f"     {Colours.RED}✗ Failed to fetch README{Colours.RESET}")
        
        print()  # Add space between repositories
    
    # Print summary
    total_repos = len(repositories)
    summary = f"{new_repositories_count}/{total_repos} unique {time_period} trending repos"
    
    # Add README location stats if any
    readme_stats = []
    for loc in ['root', 'docs']:
        for case in ['upper', 'lower']:
            count = readme_location_stats.get(f"{loc}_{case}", 0)
            if count > 0:
                readme_stats.append(f"{loc[0]}{case[0]}:{count}")
    
    if readme_stats:
        summary += f" ({', '.join(readme_stats)})"
    
    print(f"{Colours.BRIGHT_CYAN}{summary}{Colours.RESET}")
    
    return previously_seen_repos, downloaded_readmes_count, readme_fetch_failures

# 8. Main Application Flow
def parse_args():
    """
    Parse command line arguments.
    
    Returns:
        Parsed arguments object
    """
    parser = argparse.ArgumentParser(description='Check GitHub trending repositories.')
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='Enable verbose output')
    return parser.parse_args()

def main():
    """Main entry point for the GitHub trending scraper.
    
    The script processes trending repositories in the following order:
    1. Fetches all trending repositories for each time period (monthly → weekly → daily)
    2. For each repository, checks if a README exists in the local cache
    3. If not found locally, attempts to fetch and cache the README from GitHub
    4. Displays results with color-coded output
    
    The processing order (monthly → weekly → daily) is chosen to prioritize longer-term trends first,
    and to handle deduplication of repositories that appear in multiple time periods.
    
    READMEs are only fetched when needed (not found in cache) to minimize network requests.
    """
    args = parse_args()
    
    # Enable ANSI colour support on Windows
    if os.name == 'nt':
        os.system('color')
    
    # Create a scraper instance
    scraper = GitHubTrendingScraper()
    
    # Track repositories we've already seen across all time periods to avoid duplicates
    # This set stores tuples of (username, repo_name)
    repos_in_previous_periods = set()
    
    # Process each time period in order from longest to shortest (monthly → weekly → daily)
    # This ordering helps prioritize longer-term trends first and handles deduplication
    total_downloaded = 0
    total_failures = 0  # Track total README fetch failures across all time periods
    
    for timeframe in ["monthly", "weekly", "daily"]:
        time_abbr = get_time_abbreviation(timeframe)
        print(f"\n{Colours.BRIGHT_WHITE}=== Checking {timeframe} trending ==={Colours.RESET}")
        
        if args.verbose:
            print(f"[VERBOSE] Fetching {timeframe} trending repositories...", file=sys.stderr)
        
        # Get trending repositories for this timeframe
        # Note: This only fetches the repository metadata, not READMEs
        repos = scraper.get_trending_repos_in_timeframe(timeframe=timeframe, verbose=args.verbose)
        
        if args.verbose:
            print(f"[VERBOSE] Found {len(repos)} {timeframe} trending repositories", file=sys.stderr)
        
        # Display the repositories, check for READMEs, and track statistics
        # This is where README checking/fetching actually happens via print_trending_repos()
        repos_in_previous_periods, downloaded, failures = print_trending_repos(
            timeframe, repos, repos_in_previous_periods, args.verbose
        )
        
        total_downloaded += downloaded
        total_failures += failures  # Accumulate failures across all time periods
    
    # Print final summary
    print(f"\n{Colours.BRIGHT_CYAN}{len(repos_in_previous_periods)} unique trending repos. "
          f"{total_downloaded} new READMEs downloaded. "
          f"{Colours.RED if total_failures > 0 else Colours.RESET}{total_failures} missing READMEs{Colours.RESET}")

if __name__ == "__main__":
    main()
