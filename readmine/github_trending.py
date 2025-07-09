"""
GitHub Trending Scraper

This module provides functionality to scrape trending repositories from GitHub.
It uses requests to fetch the webpage and BeautifulSoup to parse the HTML content.
"""

# Standard library imports
from typing import List, Optional
from dataclasses import dataclass
import os

# Third-party imports
import requests
from bs4 import BeautifulSoup

# ANSI color codes for terminal output
class Colors:
    # Text styles
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    ITALIC = '\033[3m'
    UNDERLINE = '\033[4m'
    
    # Text colors
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    
    # Bright text colors
    BRIGHT_BLACK = '\033[90m'  # Gray
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    BRIGHT_WHITE = '\033[97m'
    
    # Background colors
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

def check_readme_exists(username: str, repo_name: str) -> bool:
    """
    Check if a README file exists for the given username and repo_name.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        
    Returns:
        bool: True if a README file exists, False otherwise
    """
    import os
    # Look for both username_reponame.md and usernamereponame.md
    readme_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'readmes')
    possible_filenames = [
        f"{username}_{repo_name}.md",
        f"{username}{repo_name}.md"
    ]
    
    return any(os.path.exists(os.path.join(readme_dir, fname)) for fname in possible_filenames)

def fetch_github_readme(username: str, repo_name: str) -> Optional[str]:
    """
    Try to fetch the README.md content from a GitHub repository.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        
    Returns:
        str: README content if found, None otherwise
    """
    import requests
    
    # Try different possible README locations
    readme_urls = [
        f"https://raw.githubusercontent.com/{username}/{repo_name}/main/README.md",
        f"https://raw.githubusercontent.com/{username}/{repo_name}/master/README.md",
        f"https://raw.githubusercontent.com/{username}/{repo_name}/main/readme.md",
        f"https://raw.githubusercontent.com/{username}/{repo_name}/master/readme.md"
    ]
    
    for url in readme_urls:
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200 and response.text.strip():
                return response.text
        except requests.RequestException:
            continue
    
    return None

def save_readme(username: str, repo_name: str, content: str) -> str:
    """
    Save README content to a file.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        content: README content to save
        
    Returns:
        str: Path to the saved file
    """
    import os
    import re
    
    # Create readmes directory if it doesn't exist
    readme_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'readmes')
    os.makedirs(readme_dir, exist_ok=True)
    
    # Sanitize filename
    safe_username = re.sub(r'[^a-zA-Z0-9_-]', '_', username)
    safe_repo = re.sub(r'[^a-zA-Z0-9_-]', '_', repo_name)
    
    # Use username_reponame.md format
    filename = os.path.join(readme_dir, f"{safe_username}_{safe_repo}.md")
    
    # Save with UTF-8 encoding and ensure newline at end of file
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)
        if not content.endswith('\n'):
            f.write('\n')
    
    return filename

def ensure_readme_fetched(username: str, repo_name: str) -> bool:
    """
    Check if we have a README, and if not, try to fetch and save it.
    
    Args:
        username: GitHub username
        repo_name: Repository name
        
    Returns:
        bool: True if we have a README (either existing or newly fetched), False otherwise
    """
    if check_readme_exists(username, repo_name):
        return True
    
    # Try to fetch the README
    readme_content = fetch_github_readme(username, repo_name)
    if readme_content:
        save_readme(username, repo_name, readme_content)
        return True
    
    return False

def print_trending_repos(since: str, repos: List[TrendingRepo], seen_repos: set, verbosity: str = "brief") -> set:
    """
    Print trending repositories with color-coded output.
    
    Args:
        since: Time period (daily, weekly, monthly)
        repos: List of TrendingRepo objects to print
        seen_repos: Set of (username, repo_name) tuples that have been seen before
        verbosity: Output verbosity level ("full" or "brief")
        
    Returns:
        Updated set of seen (username, repo_name) tuples
    """
    new_repos = 0
    
    for repo in repos:
        repo_id = (repo.username, repo.repo_name)
        is_new = repo_id not in seen_repos
        
        # For new repos, try to fetch the README
        if is_new:
            ensure_readme_fetched(repo.username, repo.repo_name)
            
        has_readme = check_readme_exists(repo.username, repo.repo_name)
        seen_repos.add(repo_id)
        
        if is_new:
            new_repos += 1
            # Bright colors for new items
            prefix = f"{Colors.BRIGHT_GREEN}●{Colors.RESET}"
            emoji = "🔥"
            title_style = f"{Colors.BOLD}{Colors.BRIGHT_WHITE}"
            url_style = f"{Colors.BRIGHT_BLUE}"
            meta_style = f"{Colors.BRIGHT_CYAN}"
        else:
            # Dim colors for seen items
            prefix = f"{Colors.BRIGHT_BLACK}●{Colors.RESET}"
            emoji = "💨"
            title_style = f"{Colors.DIM}{Colors.BRIGHT_BLACK}"
            url_style = f"{Colors.DIM}{Colors.BRIGHT_BLACK}"
            meta_style = f"{Colors.DIM}{Colors.BRIGHT_BLACK}"
        
        # Add README indicator
        readme_indicator = f" {Colors.BRIGHT_GREEN}✓{Colors.RESET}" if has_readme else ""
        reset = Colors.RESET
        
        if verbosity == "full":
            print(f"{prefix} {emoji}{readme_indicator} {title_style}{since} #{repo.rank}: {repo.username}/{repo.repo_name}{reset}")
            print(f"   {url_style}{repo.url}{reset}")
            if repo.description:
                print(f"   {title_style}{repo.description}{reset}")
            print(f"   {meta_style}📚: {repo.language}")
            print(f"   ⭐️: {repo.stars_total} ({repo.stars_this_period}) | ⫚: {repo.forks}{reset}")
            if has_readme:
                print(f"   {Colors.BRIGHT_GREEN}✓ README available{reset}")
            print()

        elif verbosity == "brief":
            print(f"{prefix} {emoji}{readme_indicator} {title_style}{since} #{repo.rank}{reset}")
            print(f"   {url_style}{repo.url}{reset}")
    
    # Summary with color
    summary_style = f"{Colors.BRIGHT_GREEN}{Colors.BOLD}" if new_repos > 0 else f"{Colors.BRIGHT_YELLOW}"
    print(f"{summary_style}Found {new_repos} new repositories in {since} trending.{Colors.RESET}")
    return seen_repos

# This block only runs when the script is executed directly (not when imported)
if __name__ == "__main__":
    # Enable ANSI color support on Windows
    if os.name == 'nt':
        os.system('color')
    
    # Create a scraper instance
    scraper = GitHubTrendingScraper()
    
    # Set to store seen repository IDs as (username, repo_name) tuples
    seen_repos = set()
    
    # Get all trending repositories
    for since in ["daily", "weekly", "monthly"]:
        print(f"\n{Colors.BRIGHT_WHITE}=== Checking {since} trending ==={Colors.RESET}")
        repos = scraper.get_trending_repos(since=since)
        seen_repos = print_trending_repos(since, repos, seen_repos, verbosity="brief")
    
    print(f"\n{Colors.BRIGHT_CYAN}Total unique repositories tracked: {len(seen_repos)}{Colors.RESET}")