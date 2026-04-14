"""
crawler.py - ULTRA DEBUG VERSION
"""

# Force UTF-8 and maximum debugging
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='ignore')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='ignore')

# IMPORT ALL REQUIRED MODULES FIRST
import os  # <--- THIS WAS MISSING
import json
import time
import traceback
import urllib3
from threading import Lock
import concurrent.futures
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

# Suppress SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Print immediately to verify script starts
print("DEBUG: crawler.py started", file=sys.stderr)
print("DEBUG: Python version:", sys.version, file=sys.stderr)
print("DEBUG: Current directory:", os.getcwd(), file=sys.stderr)
print("DEBUG: All modules imported successfully", file=sys.stderr)

OUTPUT_FILE = "data/website_data.json"
MAX_WORKERS = 3
REQUEST_TIMEOUT = 15
MAX_PAGES = 5

# Thread-safe locks
visited_lock = Lock()
results_lock = Lock()

# Global sets/lists
visited = set()
results = []
domain = ""
session = None


def get_session():
    """Get or create a requests session."""
    global session
    if session is None:
        print("DEBUG: Creating new session", file=sys.stderr)
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        })
        session.verify = False
    return session


def crawl_website_fast(start_url, max_pages=MAX_PAGES):
    """Crawler with maximum debugging."""
    global domain, visited, results
    
    print(f"\n{'='*60}", file=sys.stderr)
    print("DEBUG: crawl_website_fast ENTERED", file=sys.stderr)
    print(f"DEBUG: start_url = {start_url}", file=sys.stderr)
    print(f"DEBUG: max_pages = {max_pages}", file=sys.stderr)
    print(f"{'='*60}", file=sys.stderr)
    
    try:
        # Create data directory
        print("DEBUG: Creating data directory", file=sys.stderr)
        os.makedirs("data", exist_ok=True)
        
        # Parse domain
        print("DEBUG: Parsing URL", file=sys.stderr)
        parsed = urlparse(start_url)
        domain = parsed.netloc
        print(f"DEBUG: Domain = {domain}", file=sys.stderr)
        
        if not domain:
            print("ERROR: Invalid URL - no domain", file=sys.stderr)
            return []
        
        to_visit = {start_url}
        visited = set()
        results = []
        
        print(f"DEBUG: Starting crawl loop", file=sys.stderr)
        page_count = 0
        
        while to_visit and len(visited) < max_pages:
            url = to_visit.pop()
            if url in visited:
                continue
                
            page_count += 1
            print(f"\nDEBUG: Processing page {page_count}: {url}", file=sys.stderr)
            
            try:
                # Make request
                print("DEBUG: Making request...", file=sys.stderr)
                sess = get_session()
                response = sess.get(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
                print(f"DEBUG: Response status: {response.status_code}", file=sys.stderr)
                
                if response.status_code == 200:
                    # Parse HTML
                    print("DEBUG: Parsing HTML...", file=sys.stderr)
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Remove noise
                    for element in soup(['script', 'style', 'nav', 'footer']):
                        element.decompose()
                    
                    # Get text
                    text = soup.get_text(' ', strip=True)
                    
                    # Clean text
                    lines = (line.strip() for line in text.splitlines())
                    cleaned = ' '.join(chunk for line in lines for chunk in line.split() if chunk)
                    cleaned = cleaned[:5000]
                    
                    print(f"DEBUG: Extracted {len(cleaned)} chars", file=sys.stderr)
                    
                    if len(cleaned) > 100:
                        results.append({
                            "url": url,
                            "text": cleaned
                        })
                        print(f"DEBUG: Saved page {len(results)}", file=sys.stderr)
                    
                    # Extract links
                    print("DEBUG: Extracting links...", file=sys.stderr)
                    for link in soup.find_all('a', href=True):
                        href = link['href'].split('#')[0]
                        if href and not href.startswith(('mailto:', 'tel:')):
                            try:
                                full_url = urljoin(url, href)
                                parsed_full = urlparse(full_url)
                                if parsed_full.netloc == domain and full_url not in visited:
                                    to_visit.add(full_url)
                            except:
                                pass
                    
                    print(f"DEBUG: Queue size now: {len(to_visit)}", file=sys.stderr)
                
                visited.add(url)
                print(f"DEBUG: Visited count: {len(visited)}", file=sys.stderr)
                
            except requests.exceptions.Timeout:
                print(f"DEBUG: Timeout for {url}", file=sys.stderr)
                visited.add(url)
            except Exception as e:
                print(f"DEBUG: Error for {url}: {e}", file=sys.stderr)
                traceback.print_exc(file=sys.stderr)
                visited.add(url)
            
            # Small delay to be polite
            time.sleep(1)
        
        print(f"\nDEBUG: Crawl complete!", file=sys.stderr)
        print(f"DEBUG: Visited: {len(visited)}", file=sys.stderr)
        print(f"DEBUG: Results: {len(results)}", file=sys.stderr)
        
        # Save results
        print("DEBUG: Saving results...", file=sys.stderr)
        try:
            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2)
            print(f"DEBUG: Saved to {OUTPUT_FILE}", file=sys.stderr)
            
            # Verify file
            if os.path.exists(OUTPUT_FILE):
                size = os.path.getsize(OUTPUT_FILE)
                print(f"DEBUG: File size: {size} bytes", file=sys.stderr)
            else:
                print("DEBUG: File not found after save!", file=sys.stderr)
                
        except Exception as e:
            print(f"DEBUG: Error saving: {e}", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
        
        return results
        
    except Exception as e:
        print(f"DEBUG: CRITICAL ERROR in crawl_website_fast: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return []


if __name__ == "__main__":
    print("="*60, file=sys.stderr)
    print("DEBUG: MAIN EXECUTION STARTED", file=sys.stderr)
    print("="*60, file=sys.stderr)
    
    print(f"DEBUG: Arguments: {sys.argv}", file=sys.stderr)
    
    if len(sys.argv) > 1:
        url = sys.argv[1]
        print(f"DEBUG: URL provided: {url}", file=sys.stderr)
        
        try:
            print("DEBUG: Calling crawl_website_fast...", file=sys.stderr)
            results = crawl_website_fast(url)
            print(f"DEBUG: crawl_website_fast returned {len(results)} results", file=sys.stderr)
            
            if len(results) > 0:
                print("DEBUG: SUCCESS - exiting with code 0", file=sys.stderr)
                sys.exit(0)
            else:
                print("DEBUG: FAILURE - no results, exiting with code 1", file=sys.stderr)
                sys.exit(1)
                
        except Exception as e:
            print(f"DEBUG: UNHANDLED EXCEPTION: {e}", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
            sys.exit(1)
    else:
        print("DEBUG: No URL provided", file=sys.stderr)
        print("Usage: python crawler.py <url>", file=sys.stderr)
        sys.exit(1)