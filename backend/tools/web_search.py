import json
import requests
from bs4 import BeautifulSoup
import urllib.parse

def run_web_search(query: str) -> str:
    """Real web search tool using DuckDuckGo HTML scraper"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        encoded_query = urllib.parse.quote_plus(query)
        url = f"https://html.duckduckgo.com/html/?q={encoded_query}"
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        results = []
        for result in soup.find_all('div', class_='result'):
            title_elem = result.find('a', class_='result__url')
            snippet_elem = result.find('a', class_='result__snippet')
            
            if title_elem and snippet_elem:
                results.append({
                    "title": title_elem.text.strip(),
                    "snippet": snippet_elem.text.strip(),
                    "link": title_elem.get('href', '')
                })
                
            if len(results) >= 3:
                break
                
        if not results:
            return json.dumps([{"error": "No precise news or datable results found. Please ask something else."}])
            
        return json.dumps(results)
    except Exception as e:
        return json.dumps([{"error": f"Failed to search: {str(e)}"}])

TOOL_DEF = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for real-time information. Returns a list of search results.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                }
            },
            "required": ["query"]
        }
    }
}
