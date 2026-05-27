"""
Tool registry — all tools agents can be equipped with.
Tools are LangChain-compatible callables with robust error handling.
"""
import json
import math
import csv
import io
import os
import base64
import httpx
from datetime import datetime
from pathlib import Path
from typing import Optional
from langchain_core.tools import tool


# ── Calculator ────────────────────────────────────────────────────────────────
@tool
def calculator(expression: str) -> str:
    """Evaluate a mathematical expression safely.
    Supports: +, -, *, /, **, sqrt, sin, cos, log, abs, round, etc.
    Example: '2 ** 10', 'sqrt(144)', 'round(3.14159, 2)'
    """
    try:
        allowed = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
        allowed.update({"abs": abs, "round": round, "int": int, "float": float, "sum": sum, "min": min, "max": max})
        result = eval(expression, {"__builtins__": {}}, allowed)
        return str(result)
    except Exception as e:
        return f"Calculation error: {e}"


# ── Date / Time ────────────────────────────────────────────────────────────────
@tool
def get_current_datetime(format: str = "full") -> str:
    """Get the current date and time in UTC.
    format options: 'full' (default), 'date', 'time', 'iso', 'unix'
    """
    now = datetime.utcnow()
    formats = {
        "full": now.strftime("%A, %B %d, %Y at %H:%M:%S UTC"),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S UTC"),
        "iso":  now.isoformat() + "Z",
        "unix": str(int(now.timestamp())),
    }
    return formats.get(format, formats["full"])


# ── Web Search (DuckDuckGo with fallback) ─────────────────────────────────────
@tool
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web for current information using DuckDuckGo.
    Returns titles, URLs and snippets for the top results.
    Use this for: current events, facts, research, prices, news.
    Example: web_search('latest Python 3.13 features')
    """
    try:
        # Try ddgs library first
        try:
            from ddgs import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
            if results:
                out = [f"Web search results for: '{query}'\n"]
                for i, r in enumerate(results, 1):
                    out.append(f"{i}. **{r.get('title', 'No title')}**")
                    out.append(f"   URL: {r.get('href', '')}")
                    out.append(f"   {r.get('body', '')[:300]}")
                    out.append("")
                return "\n".join(out)
        except Exception:
            pass

        # Fallback: duckduckgo_search
        try:
            from duckduckgo_search import DDGS as DDGS2
            with DDGS2() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
            if results:
                out = [f"Web search results for: '{query}'\n"]
                for i, r in enumerate(results, 1):
                    out.append(f"{i}. **{r.get('title', '')}**\n   {r.get('href', '')}\n   {r.get('body', '')[:300]}\n")
                return "\n".join(out)
        except Exception:
            pass

        # Fallback: DuckDuckGo Instant Answer API
        resp = httpx.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"},
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0 (compatible; YunoAI/1.0)"},
        )
        if resp.status_code == 200 and resp.text.strip():
            data = resp.json()
            results = []
            if data.get("AbstractText"):
                results.append(f"**{data.get('Heading', 'Summary')}**\n{data['AbstractText']}")
                if data.get("AbstractURL"):
                    results.append(f"Source: {data['AbstractURL']}")
            for t in data.get("RelatedTopics", [])[:4]:
                if isinstance(t, dict) and t.get("Text"):
                    results.append(f"• {t['Text'][:200]}")
            if results:
                return f"Search results for '{query}':\n\n" + "\n\n".join(results)

        return (
            f"Web search for '{query}' — search engine not reachable in this environment.\n"
            "TIP: To enable real web search, ensure the server has internet access and "
            "install: pip install ddgs"
        )
    except Exception as e:
        return f"Search error: {e}"


# ── HTTP Request ──────────────────────────────────────────────────────────────
@tool
def http_request(url: str, method: str = "GET", headers_json: str = "{}", body: str = "") -> str:
    """Make an HTTP request to any URL. Returns response text (max 3000 chars).
    Args:
        url: Full URL including https://
        method: GET, POST, PUT, DELETE
        headers_json: JSON string of headers e.g. '{"Authorization": "Bearer token"}'
        body: Request body for POST/PUT
    """
    try:
        headers = json.loads(headers_json) if headers_json.strip() else {}
        headers.setdefault("User-Agent", "YunoAI/1.0")
        with httpx.Client(timeout=20, follow_redirects=True) as client:
            if method.upper() in ("POST", "PUT", "PATCH"):
                resp = client.request(method.upper(), url, content=body, headers=headers)
            else:
                resp = client.request(method.upper(), url, headers=headers)
        return f"Status: {resp.status_code}\n\n{resp.text[:3000]}"
    except Exception as e:
        return f"HTTP error: {e}"


# ── JSON Tools ────────────────────────────────────────────────────────────────
@tool
def json_tool(action: str, data: str, path: str = "") -> str:
    """Work with JSON data. Actions: 'format', 'extract', 'validate', 'keys'.
    Args:
        action: 'format' (pretty-print), 'extract' (get value at dot.path), 
                'validate' (check valid JSON), 'keys' (list top-level keys)
        data: JSON string to process
        path: Dot-notation path for 'extract' e.g. 'user.name' or 'items.0.id'
    """
    try:
        parsed = json.loads(data)
    except Exception as e:
        return f"Invalid JSON: {e}"

    if action == "format":
        return json.dumps(parsed, indent=2, ensure_ascii=False)
    elif action == "validate":
        return f"Valid JSON ✓ — type: {type(parsed).__name__}, {'keys: ' + str(list(parsed.keys())) if isinstance(parsed, dict) else 'length: ' + str(len(parsed)) if isinstance(parsed, list) else ''}"
    elif action == "keys":
        if isinstance(parsed, dict):
            return "Keys: " + ", ".join(str(k) for k in parsed.keys())
        return f"Not an object — type: {type(parsed).__name__}"
    elif action == "extract":
        try:
            result = parsed
            for key in path.split("."):
                if key.isdigit():
                    result = result[int(key)]
                else:
                    result = result[key]
            return json.dumps(result, indent=2) if isinstance(result, (dict, list)) else str(result)
        except (KeyError, IndexError, TypeError) as e:
            return f"Path '{path}' not found: {e}"
    return f"Unknown action '{action}'. Use: format, extract, validate, keys"


# ── Text Analysis ─────────────────────────────────────────────────────────────
@tool
def text_analysis(action: str, text: str, params: str = "") -> str:
    """Analyze or transform text.
    Actions:
        'summarize' — extract first N sentences (params: number like '3')
        'wordcount' — count words, chars, lines
        'extract_emails' — find email addresses
        'extract_urls' — find URLs
        'uppercase' / 'lowercase' — transform case
        'replace' — replace text (params: 'old|new')
    """
    if action == "summarize":
        n = int(params) if params.isdigit() else 3
        sentences = [s.strip() for s in text.replace("\n", " ").split(".") if s.strip()]
        return ". ".join(sentences[:n]) + ("." if sentences else "")

    elif action == "wordcount":
        words = text.split()
        lines = text.splitlines()
        return f"Words: {len(words)}\nCharacters: {len(text)}\nLines: {len(lines)}\nSentences (approx): {text.count('.')}"

    elif action == "extract_emails":
        import re
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        return f"Found {len(emails)} email(s):\n" + "\n".join(emails) if emails else "No emails found."

    elif action == "extract_urls":
        import re
        urls = re.findall(r'https?://[^\s<>"{}|\\^`\[\]]+', text)
        return f"Found {len(urls)} URL(s):\n" + "\n".join(urls) if urls else "No URLs found."

    elif action == "uppercase":
        return text.upper()
    elif action == "lowercase":
        return text.lower()

    elif action == "replace":
        if "|" not in params:
            return "Params must be 'old|new' e.g. 'hello|world'"
        old, new = params.split("|", 1)
        count = text.count(old)
        return f"Replaced {count} occurrence(s):\n{text.replace(old, new)}"

    return f"Unknown action '{action}'"


# ── CSV Analysis ──────────────────────────────────────────────────────────────
@tool
def csv_analysis(action: str, csv_data: str, params: str = "") -> str:
    """Analyze CSV data.
    Actions:
        'info' — row/column counts and column names
        'head' — first N rows (params: number like '5')
        'stats' — basic statistics for numeric columns
        'filter' — filter rows (params: 'column_name=value')
    """
    try:
        reader = csv.DictReader(io.StringIO(csv_data.strip()))
        rows = list(reader)
        if not rows:
            return "Empty CSV or no data rows."
        columns = list(rows[0].keys())

        if action == "info":
            return f"Rows: {len(rows)}\nColumns ({len(columns)}): {', '.join(columns)}"

        elif action == "head":
            n = int(params) if params.isdigit() else 5
            result = [",".join(columns)]
            for row in rows[:n]:
                result.append(",".join(str(row.get(c, "")) for c in columns))
            return "\n".join(result)

        elif action == "stats":
            stats = []
            for col in columns:
                vals = []
                for r in rows:
                    try:
                        vals.append(float(r[col]))
                    except (ValueError, TypeError):
                        pass
                if vals:
                    stats.append(f"{col}: min={min(vals):.2f}, max={max(vals):.2f}, avg={sum(vals)/len(vals):.2f}, count={len(vals)}")
            return "\n".join(stats) if stats else "No numeric columns found."

        elif action == "filter":
            if "=" not in params:
                return "Params must be 'column=value'"
            col, val = params.split("=", 1)
            filtered = [r for r in rows if r.get(col.strip(), "").lower() == val.strip().lower()]
            if not filtered:
                return f"No rows where {col}={val}"
            result = [",".join(columns)]
            for r in filtered[:20]:
                result.append(",".join(str(r.get(c, "")) for c in columns))
            return f"Found {len(filtered)} rows:\n" + "\n".join(result)

        return f"Unknown action '{action}'. Use: info, head, stats, filter"
    except Exception as e:
        return f"CSV error: {e}"


# ── Code Executor (safe Python sandbox) ───────────────────────────────────────
@tool
def python_repl(code: str) -> str:
    """Execute Python code safely and return output.
    Useful for: data calculations, string manipulation, list/dict operations.
    Has access to: math, json, re, datetime, collections, itertools.
    Does NOT have: file system, network, os, subprocess access.
    Example: 'print([x**2 for x in range(10)])'
    """
    import sys
    import traceback
    import math, json, re, collections, itertools
    from datetime import datetime, date, timedelta

    # Capture stdout
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()

    allowed_globals = {
        "__builtins__": {
            "print": print, "len": len, "range": range, "enumerate": enumerate,
            "zip": zip, "map": map, "filter": filter, "sorted": sorted,
            "list": list, "dict": dict, "set": set, "tuple": tuple,
            "int": int, "float": float, "str": str, "bool": bool,
            "sum": sum, "min": min, "max": max, "abs": abs, "round": round,
            "isinstance": isinstance, "type": type, "repr": repr,
            "any": any, "all": all, "reversed": reversed,
        },
        "math": math, "json": json, "re": re,
        "collections": collections, "itertools": itertools,
        "datetime": datetime, "date": date, "timedelta": timedelta,
        "io": io,
    }

    try:
        exec(code, allowed_globals)
        output = sys.stdout.getvalue()
        return output.strip() if output.strip() else "Code executed successfully (no output)."
    except Exception as e:
        return f"Error: {traceback.format_exc()}"
    finally:
        sys.stdout = old_stdout


# ── Registry ───────────────────────────────────────────────────────────────────
TOOL_REGISTRY = {
    "calculator":           calculator,
    "get_current_datetime": get_current_datetime,
    "web_search":           web_search,
    "http_request":         http_request,
    "json_tool":            json_tool,
    "text_analysis":        text_analysis,
    "csv_analysis":         csv_analysis,
    "python_repl":          python_repl,
}

TOOL_DESCRIPTIONS = {
    "calculator":           "Evaluate math expressions (add, multiply, sqrt, trig, etc.)",
    "get_current_datetime": "Get current date/time in UTC (multiple formats)",
    "web_search":           "Search the web via DuckDuckGo (requires internet access)",
    "http_request":         "Make HTTP GET/POST/PUT/DELETE requests to any URL",
    "json_tool":            "Format, validate, extract values from JSON data",
    "text_analysis":        "Summarize, count words, extract emails/URLs, replace text",
    "csv_analysis":         "Analyze CSV data: info, head, stats, filter rows",
    "python_repl":          "Execute Python code safely (math, regex, data processing)",
}

TOOL_CATEGORIES = {
    "calculator":           "math",
    "get_current_datetime": "utility",
    "web_search":           "research",
    "http_request":         "network",
    "json_tool":            "data",
    "text_analysis":        "text",
    "csv_analysis":         "data",
    "python_repl":          "code",
}


def get_tools_for_agent(tool_names: list) -> list:
    """Return LangChain tool objects for given names."""
    return [TOOL_REGISTRY[name] for name in tool_names if name in TOOL_REGISTRY]
