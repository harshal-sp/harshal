import urllib.request
import urllib.parse
import re
import html
import typer
from rich.panel import Panel
from rich.table import Table
from harshal.core.console import console
from harshal.core.ai import query_ai
from harshal.core.database import add_xp

app = typer.Typer(help="Web search commands")

def search_ddg(query: str) -> list[dict]:
    """Scrape DuckDuckGo HTML search results."""
    encoded_query = urllib.parse.quote(query)
    url = f"https://html.duckduckgo.com/html/?q={encoded_query}"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    req = urllib.request.Request(url, headers=headers)
    
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            html_content = response.read().decode("utf-8")
    except Exception as e:
        console.print(f"[warning]Search request failed: {e}[/warning]")
        return []
        
    # Regex fallback to find title, link and snippet
    # First split by result blocks
    results = []
    # DuckDuckGo HTML uses <div class="result body ..."> or similar
    blocks = re.findall(r'<div class="[^"]*result__body[^"]*">(.*?)</div>\s*</div>', html_content, re.DOTALL)
    
    # If no blocks found, try matching links_main
    if not blocks:
        blocks = re.findall(r'<div class="links_main[^"]*">(.*?)</div>\s*</div>', html_content, re.DOTALL)
        
    for block in blocks:
        # Extract title and URL
        # Look for the result__title link
        link_title_match = re.search(r'<a class="result__url"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.DOTALL)
        if not link_title_match:
            # Try a generic link
            link_title_match = re.search(r'<a[^>]+href="([^"]+)"[^>]*class="result__snippet"[^>]*>(.*?)</a>', block, re.DOTALL)
            
        snippet_match = re.search(r'<a class="result__snippet"[^>]*>(.*?)</a>', block, re.DOTALL)
        if not snippet_match:
            snippet_match = re.search(r'<div class="result__snippet"[^>]*>(.*?)</div>', block, re.DOTALL)
            
        if link_title_match:
            link = link_title_match.group(1)
            title_raw = link_title_match.group(2)
            title = re.sub(r'<[^<]+?>', '', title_raw).strip()
            
            # Un-redirect URL
            # DDG URLs are like: //duckduckgo.com/l/?kh=-1&uddg=https%3A%2F%2Fexample.com
            if "uddg=" in link:
                parsed = urllib.parse.urlparse(link)
                qs = urllib.parse.parse_qs(parsed.query)
                if "uddg" in qs:
                    link = qs["uddg"][0]
            elif link.startswith("//"):
                link = "https:" + link
                
            snippet = ""
            if snippet_match:
                snippet_raw = snippet_match.group(1)
                snippet = re.sub(r'<[^<]+?>', '', snippet_raw).strip()
                
            results.append({
                "title": html.unescape(title),
                "link": html.unescape(link),
                "snippet": html.unescape(snippet)
            })
            
    return results[:8]  # Limit to top 8 results

@app.callback(invoke_without_command=True)
def search(
    ctx: typer.Context,
    query: str = typer.Argument(..., help="Search query"),
    ai: bool = typer.Option(False, "--ai", "-a", help="Use AI to summarize search results"),
):
    """Search the web for a query and return formatted results or an AI summary."""
    if ctx.invoked_subcommand is not None:
        return

    with console.status(f"[accent]Searching for '{query}'...[/accent]"):
        results = search_ddg(query)
        
    if not results:
        console.print("[warning]No results found or request timed out.[/warning]")
        raise typer.Exit(0)
        
    if ai:
        # Pass top results to AI for summary
        context_str = ""
        for i, res in enumerate(results, 1):
            context_str += f"[{i}] {res['title']}\nSource: {res['link']}\nSnippet: {res['snippet']}\n\n"
            
        prompt = (
            f"You are given search results for the query '{query}'. "
            f"Please synthesize and summarize them into a comprehensive, bulleted answer. "
            f"Reference the source bracket numbers (e.g. [1], [2]) where appropriate. "
            f"Keep it professional and helpful, but matching your personality. "
            f"Search Results:\n{context_str}"
        )
        
        with console.status("[accent]AI is synthesizing search results...[/accent]"):
            summary = query_ai(prompt)
            
        console.print(Panel(summary, title=f"🔍 AI Search Synthesis: {query}", border_style="green"))
        
        # Display short list of sources
        console.print("\n[bold]Sources:[/bold]")
        for i, res in enumerate(results[:5], 1):
            console.print(f"[{i}] [cyan][link={res['link']}]{res['title']}[/link][/cyan] - [dim][link={res['link']}]{res['link']}[/link][/dim]")
            
        add_xp("ai_search", 15)
    else:
        # Display standard results
        console.print(f"\n[bold]Search results for:[/bold] [yellow]{query}[/yellow]\n")
        
        for i, res in enumerate(results, 1):
            console.print(f"[bold green]{i}. [link={res['link']}]{res['title']}[/link][/bold green]")
            console.print(f"   [dim][link={res['link']}]{res['link']}[/link][/dim]")
            if res['snippet']:
                console.print(f"   {res['snippet']}")
            console.print("")
            
        add_xp("web_search", 5)
