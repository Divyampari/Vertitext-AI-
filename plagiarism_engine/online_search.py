"""VeriText AI — Online Source Search Module

Integrates authorized web search (Brave Search API) to find publicly indexed
web sources and PDF documents matching distinctive passages from the submitted text.

Features:
- Extracts representative distinctive passages for queries (never submits whole doc blindly)
- Calls authorized Brave Search API with safe timeouts and rate limit handling
- Discovers both general web pages and public PDF candidates (filetype:pdf)
- Performs safe, size-limited verification of readable page/PDF content
- Compares text with exact and normalized containment metrics
- Distinguishes 'search result found' from 'text similarity verified'
- Never fakes or simulates results; reports unconfigured or failed API state cleanly
"""

import os
import re
import urllib.parse
from typing import Dict, List, Optional, Tuple, Any

import requests
from bs4 import BeautifulSoup

# Try importing fitz (PyMuPDF) for PDF candidate text verification
try:
    import fitz
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False


BRAVE_SEARCH_ENDPOINT = "https://api.search.brave.com/res/v1/web/search"
TAVILY_SEARCH_ENDPOINT = "https://api.tavily.com/search"
DEFAULT_TIMEOUT_SEC = 5
MAX_FETCH_BYTES = 500_000  # 500 KB limit to prevent memory bloat
SAFE_USER_AGENT = "VeriText-AI-Academic-Analyzer/1.0 (Educational Academic Integrity Checker)"


def get_tavily_api_key() -> Optional[str]:
    """Retrieve the Tavily Search API key from environment or Streamlit secrets."""
    key = os.environ.get("TAVILY_API_KEY")
    if key and key.strip():
        return key.strip()

    try:
        import streamlit as st
        if hasattr(st, "secrets") and "TAVILY_API_KEY" in st.secrets:
            k = st.secrets["TAVILY_API_KEY"]
            if k and str(k).strip():
                return str(k).strip()
    except Exception:
        pass

    return None


def get_brave_api_key() -> Optional[str]:
    """Retrieve the Brave Search API key from environment or Streamlit secrets.
    
    Returns:
        The API key string if found and non-empty, otherwise None.
    """
    key = os.environ.get("BRAVE_SEARCH_API_KEY")
    if key and key.strip():
        return key.strip()

    # Try Streamlit secrets if running inside Streamlit
    try:
        import streamlit as st
        if hasattr(st, "secrets") and "BRAVE_SEARCH_API_KEY" in st.secrets:
            k = st.secrets["BRAVE_SEARCH_API_KEY"]
            if k and str(k).strip():
                return str(k).strip()
    except Exception:
        pass

    return None


def get_active_search_provider() -> Tuple[Optional[str], Optional[str]]:
    """Return (provider_name, api_key) where provider_name is 'tavily' or 'brave'.
    
    Prefers Tavily (generous free-tier provider), falling back to Brave Search.
    """
    tavily_key = get_tavily_api_key()
    if tavily_key:
        return "tavily", tavily_key
    brave_key = get_brave_api_key()
    if brave_key:
        return "brave", brave_key
    return None, None


def is_online_search_available() -> bool:
    """Check if online search can be performed (i.e. any API key configured)."""
    provider, key = get_active_search_provider()
    return provider is not None


def extract_domain(url: str) -> str:
    """Safely extract the domain / netloc from a URL."""
    try:
        parsed = urllib.parse.urlparse(url)
        return parsed.netloc or parsed.path.split("/")[0]
    except Exception:
        return "unknown"


def is_safe_public_url(url: str) -> bool:
    """Validate that the URL is a safe public HTTP/HTTPS URL and not local/loopback."""
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        host = (parsed.hostname or "").lower()
        # Disallow loopback / private IP / localhost
        if not host:
            return False
        if host in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
            return False
        if host.startswith("192.168.") or host.startswith("10.") or host.startswith("172.16."):
            return False
        return True
    except Exception:
        return False


def extract_distinctive_queries(text: str, max_queries: int = 3) -> List[str]:
    """Select representative, informative sentences from text to use as search queries.
    
    Filters out short or boilerplate sentences, ranks by lexical richness,
    and formats them as suitable search queries.
    """
    if not text or not text.strip():
        return []

    # Split into sentences using punctuation
    raw_sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    candidates = []

    for s in raw_sentences:
        clean = re.sub(r'\s+', ' ', s).strip()
        # Keep informative sentences: 40 to 220 chars
        if 40 <= len(clean) <= 220:
            words = [w.lower() for w in re.findall(r'[a-zA-Z]{3,}', clean)]
            if len(words) >= 6:
                # Lexical richness score: unique words / total words + length bonus
                unique_ratio = len(set(words)) / float(len(words))
                avg_word_len = sum(len(w) for w in words) / float(len(words))
                score = (unique_ratio * 1.5) + (avg_word_len * 0.1)
                candidates.append((score, clean))

    # Sort descending by score
    candidates.sort(key=lambda x: x[0], reverse=True)

    selected = []
    seen = set()
    for _, sent in candidates:
        # Use first 8-12 content words or clean phrase for search query
        words = sent.split()
        if len(words) > 12:
            query = " ".join(words[:12])
        else:
            query = sent

        # Remove special characters that disrupt search syntax
        query = re.sub(r'[\'\"\[\]\(\)\{\}\<\>]', '', query).strip()
        if query and query.lower() not in seen:
            seen.add(query.lower())
            selected.append(query)
            if len(selected) >= max_queries:
                break

    return selected


def query_brave_search(
    query: str,
    api_key: str,
    count: int = 5,
    extra_params: Optional[dict] = None
) -> Dict[str, Any]:
    """Execute a web search query against the Brave Search API.
    
    Args:
        query: Search query string.
        api_key: Brave Search API subscription token.
        count: Max results to request (default 5, max 20).
        extra_params: Optional additional query parameters.
        
    Returns:
        Dict containing either parsed results or error details.
    """
    if not api_key:
        return {"error": "Missing Brave Search API Key"}

    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": api_key,
        "User-Agent": SAFE_USER_AGENT,
    }

    params = {
        "q": query,
        "count": min(max(count, 1), 20),
        "text_decorations": "false",
        "spellcheck": "false",
    }
    if extra_params:
        params.update(extra_params)

    try:
        response = requests.get(
            BRAVE_SEARCH_ENDPOINT,
            headers=headers,
            params=params,
            timeout=DEFAULT_TIMEOUT_SEC,
        )

        if response.status_code == 200:
            return response.json()
        elif response.status_code == 401:
            return {"error": "Invalid or expired Brave Search API Key (HTTP 401)"}
        elif response.status_code == 429:
            return {"error": "Brave Search API rate limit exceeded (HTTP 429)"}
        else:
            return {"error": f"Search API error (HTTP {response.status_code}): {response.text[:200]}"}
    except requests.exceptions.Timeout:
        return {"error": "Search API request timed out (5s limit)"}
    except requests.exceptions.RequestException as e:
        return {"error": f"Search API network connection failed: {str(e)}"}
    except Exception as e:
        return {"error": f"Unexpected search error: {str(e)}"}


def query_tavily_search(
    query: str,
    api_key: str,
    count: int = 5,
) -> Dict[str, Any]:
    """Execute a web search query against the Tavily Search API.
    
    Args:
        query: Search query string.
        api_key: Tavily Search API key.
        count: Max results to return.
        
    Returns:
        Dict containing either parsed results or error details.
    """
    if not api_key:
        return {"error": "Missing Tavily Search API Key"}

    headers = {
        "Content-Type": "application/json",
        "User-Agent": SAFE_USER_AGENT,
    }
    payload = {
        "api_key": api_key,
        "query": query,
        "search_depth": "basic",
        "include_answer": False,
        "include_raw_content": False,
        "max_results": min(max(count, 1), 10),
    }

    try:
        response = requests.post(
            TAVILY_SEARCH_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=DEFAULT_TIMEOUT_SEC,
        )

        if response.status_code == 200:
            return response.json()
        elif response.status_code == 401:
            return {"error": "Invalid or expired Tavily Search API Key (HTTP 401)"}
        elif response.status_code == 429:
            return {"error": "Tavily Search API rate limit exceeded (HTTP 429)"}
        else:
            return {"error": f"Tavily Search API error (HTTP {response.status_code}): {response.text[:200]}"}
    except requests.exceptions.Timeout:
        return {"error": "Tavily Search API request timed out (5s limit)"}
    except requests.exceptions.RequestException as e:
        return {"error": f"Tavily Search API network connection failed: {str(e)}"}
    except Exception as e:
        return {"error": f"Unexpected search error: {str(e)}"}


def safe_fetch_page_text(url: str, max_bytes: int = MAX_FETCH_BYTES, timeout: int = 4) -> Tuple[Optional[str], str]:
    """Safely fetch public webpage or PDF content with timeouts, size limits, and safe parsing.
    
    Returns:
        (extracted_text, status_message)
    """
    if not is_safe_public_url(url):
        return None, "Invalid or disallowed URL scheme/host"

    headers = {
        "User-Agent": SAFE_USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/pdf,*/*",
    }

    try:
        with requests.get(url, headers=headers, timeout=timeout, stream=True) as resp:
            if resp.status_code != 200:
                return None, f"HTTP {resp.status_code} returned by host"

            content_type = resp.headers.get("Content-Type", "").lower()
            
            # Read bounded content
            raw_bytes = b""
            for chunk in resp.iter_content(chunk_size=16384):
                raw_bytes += chunk
                if len(raw_bytes) > max_bytes:
                    break  # Stop fetching beyond limit

            # Case A: PDF Document
            if "application/pdf" in content_type or url.lower().endswith(".pdf"):
                if not PYMUPDF_AVAILABLE:
                    return None, "PDF candidate found (PyMuPDF not available for text extraction)"
                try:
                    doc = fitz.open(stream=raw_bytes, filetype="pdf")
                    extracted_pages = []
                    # Read max first 5 pages to be safe & responsive
                    for i in range(min(5, doc.page_count)):
                        page = doc.load_page(i)
                        extracted_pages.append(page.get_text("text"))
                    doc.close()
                    full_text = "\n".join(extracted_pages).strip()
                    if full_text:
                        return full_text, "Successfully extracted public PDF text"
                    return None, "PDF opened but contains no selectable text (scanned/image)"
                except Exception as e:
                    return None, f"PDF extraction failed: {str(e)[:100]}"

            # Case B: HTML Webpage
            try:
                # Decode using response encoding or utf-8 fallback
                html_text = raw_bytes.decode(resp.encoding or "utf-8", errors="replace")
                soup = BeautifulSoup(html_text, "html.parser")
                
                # Remove script and style elements
                for script in soup(["script", "style", "nav", "footer", "header", "noscript"]):
                    script.extract()

                text = soup.get_text(separator=" ", strip=True)
                clean_text = re.sub(r'\s+', ' ', text).strip()
                if len(clean_text) > 100:
                    return clean_text, "Successfully extracted webpage text"
                return None, "Webpage content too short or restricted"
            except Exception as e:
                return None, f"HTML parsing error: {str(e)[:100]}"

    except requests.exceptions.Timeout:
        return None, "Page retrieval timed out"
    except requests.exceptions.RequestException:
        return None, "Unable to verify page content (connection refused or protected)"
    except Exception as e:
        return None, f"Unable to verify page content ({str(e)[:80]})"


def normalize_for_matching(text: str) -> str:
    """Normalize text for robust comparison (lowercase, collapsed spaces, punctuation removed)."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def calculate_evidence_similarity(submitted_passage: str, candidate_text: Optional[str], snippet: str) -> Tuple[float, str, bool, str]:
    """Compare a submitted passage with candidate text / search snippet.
    
    Returns:
        (similarity_score, match_type, is_verified, matched_excerpt)
    """
    norm_passage = normalize_for_matching(submitted_passage)
    passage_words = set(norm_passage.split())
    if not passage_words:
        return 0.0, "No Match", False, ""

    # 1. Compare against full extracted text if available
    if candidate_text:
        norm_cand = normalize_for_matching(candidate_text)
        
        # Check Exact Containment
        if norm_passage in norm_cand:
            return 1.0, "Exact Text Match", True, submitted_passage

        # Check N-gram or High Overlap (Phrasal / Paraphrased)
        passage_word_list = norm_passage.split()
        if len(passage_word_list) >= 6:
            # 5-gram check
            five_grams = [" ".join(passage_word_list[i:i+5]) for i in range(len(passage_word_list)-4)]
            matched_grams = sum(1 for g in five_grams if g in norm_cand)
            if five_grams and (matched_grams / float(len(five_grams))) >= 0.7:
                score = round(0.85 + 0.15 * (matched_grams / float(len(five_grams))), 2)
                return score, "Substantial Overlap (Paraphrased)", True, submitted_passage

        # Token Jaccard / Containment against sliding windows of candidate text
        cand_words = set(norm_cand.split())
        shared = passage_words.intersection(cand_words)
        containment = len(shared) / float(len(passage_words))
        if containment >= 0.70:
            return round(containment, 2), "High Word Overlap", True, f"{len(shared)} matching words found in source text"
        elif containment >= 0.50:
            return round(containment * 0.8, 2), "Moderate Overlap", True, f"{len(shared)} common thematic words in source"

    # 2. If full text unavailable, evaluate search snippet
    if snippet:
        norm_snippet = normalize_for_matching(snippet)
        if norm_passage in norm_snippet:
            return 0.90, "Search Snippet Exact Match (Page unverified)", False, snippet

        snippet_words = set(norm_snippet.split())
        shared_snippet = passage_words.intersection(snippet_words)
        if len(passage_words) > 0:
            snippet_ratio = len(shared_snippet) / float(len(passage_words))
            if snippet_ratio >= 0.60:
                return round(snippet_ratio * 0.75, 2), "Search Snippet Overlap (Page unverified)", False, snippet

    # 3. Candidate source found, but text match unverified
    return 0.0, "Candidate Source (No verified match)", False, ""


def perform_online_source_search(
    text: str,
    max_queries: int = 3,
    verify_pages: bool = True,
    include_pdf_search: bool = True,
) -> Dict[str, Any]:
    """Execute complete online source search pipeline for a submitted document.
    
    1. Checks API key configuration.
    2. Extracts representative distinctive sentences as search queries.
    3. Queries Brave Search API for web results and PDF candidates.
    4. Safely retrieves page/PDF contents where possible to verify textual similarity.
    5. Deduplicates, scores, and structures all findings.
    
    Returns:
        Structured dict with web_matches, pdf_candidates, queries_run, and summary metrics.
    """
    provider, api_key = get_active_search_provider()
    if not provider or not api_key:
        return {
            "is_configured": False,
            "api_key_present": False,
            "provider": None,
            "queries_run": [],
            "web_matches": [],
            "pdf_candidates": [],
            "summary": {
                "total_sources_found": 0,
                "verified_matches_count": 0,
                "candidate_sources_count": 0,
                "highest_online_similarity": 0.0,
            },
            "status_message": (
                "Online search API key is not configured. Web similarity search was skipped. "
                "Local reference library analysis remains 100% functional."
            ),
            "setup_instructions": (
                "To enable genuine public web and PDF search, add an API key to "
                "`.streamlit/secrets.toml` or your environment variables:\n\n"
                "• **Option A (Recommended — Free Tier):** Tavily Search API\n"
                "  `TAVILY_API_KEY = \"tvly-...\"` (Free 1,000 queries/month at https://app.tavily.com)\n\n"
                "• **Option B:** Brave Search API\n"
                "  `BRAVE_SEARCH_API_KEY = \"BSA...\"` (Free tier at https://api-dashboard.search.brave.com)"
            ),
        }

    queries = extract_distinctive_queries(text, max_queries=max_queries)
    if not queries:
        return {
            "is_configured": True,
            "api_key_present": True,
            "provider": provider,
            "queries_run": [],
            "web_matches": [],
            "pdf_candidates": [],
            "summary": {
                "total_sources_found": 0,
                "verified_matches_count": 0,
                "candidate_sources_count": 0,
                "highest_online_similarity": 0.0,
            },
            "status_message": "Document text was too short or did not contain distinctive query sentences.",
        }

    web_results_by_url: Dict[str, dict] = {}
    pdf_results_by_url: Dict[str, dict] = {}
    errors_encountered = []

    for query in queries:
        # Standard web search query
        if provider == "tavily":
            resp = query_tavily_search(query, api_key=api_key, count=4)
            if "error" in resp:
                errors_encountered.append(resp["error"])
                continue
            web_items = resp.get("results", [])
            for item in web_items:
                url = item.get("url", "")
                if not is_safe_public_url(url):
                    continue
                title = item.get("title", "")
                snippet = item.get("content", "")
                domain = extract_domain(url)
                is_pdf = url.lower().endswith(".pdf")

                if url not in web_results_by_url and not is_pdf:
                    web_results_by_url[url] = {
                        "title": title,
                        "url": url,
                        "domain": domain,
                        "snippet": snippet,
                        "is_pdf": False,
                        "query_used": query,
                        "submitted_passage": query,
                    }
                elif is_pdf and url not in pdf_results_by_url:
                    pdf_results_by_url[url] = {
                        "title": title,
                        "url": url,
                        "domain": domain,
                        "snippet": snippet,
                        "is_pdf": True,
                        "query_used": query,
                        "submitted_passage": query,
                    }

            # Tavily PDF Search
            if include_pdf_search and len(pdf_results_by_url) < 3:
                pdf_query = f"{query} filetype:pdf"
                pdf_resp = query_tavily_search(pdf_query, api_key=api_key, count=3)
                if "results" in pdf_resp:
                    for item in pdf_resp.get("results", []):
                        p_url = item.get("url", "")
                        if is_safe_public_url(p_url) and p_url not in pdf_results_by_url:
                            pdf_results_by_url[p_url] = {
                                "title": item.get("title", "Online PDF Document"),
                                "url": p_url,
                                "domain": extract_domain(p_url),
                                "snippet": item.get("content", ""),
                                "is_pdf": True,
                                "query_used": pdf_query,
                                "submitted_passage": query,
                            }
        else:
            # Brave search query
            resp = query_brave_search(query, api_key=api_key, count=4)
            if "error" in resp:
                errors_encountered.append(resp["error"])
                continue

            web_items = resp.get("web", {}).get("results", [])
            for item in web_items:
                url = item.get("url", "")
                if not is_safe_public_url(url):
                    continue

                title = item.get("title", "")
                snippet = item.get("description", "")
                domain = extract_domain(url)
                is_pdf = url.lower().endswith(".pdf") or "application/pdf" in item.get("content_type", "")

                if url not in web_results_by_url and not is_pdf:
                    web_results_by_url[url] = {
                        "title": title,
                        "url": url,
                        "domain": domain,
                        "snippet": snippet,
                        "is_pdf": False,
                        "query_used": query,
                        "submitted_passage": query,
                    }
                elif is_pdf and url not in pdf_results_by_url:
                    pdf_results_by_url[url] = {
                        "title": title,
                        "url": url,
                        "domain": domain,
                        "snippet": snippet,
                        "is_pdf": True,
                        "query_used": query,
                        "submitted_passage": query,
                    }

            # Dedicated PDF search query if requested
            if include_pdf_search and len(pdf_results_by_url) < 3:
                pdf_query = f"{query} filetype:pdf"
                pdf_resp = query_brave_search(pdf_query, api_key=api_key, count=3)
                if "web" in pdf_resp:
                    for item in pdf_resp["web"].get("results", []):
                        p_url = item.get("url", "")
                        if is_safe_public_url(p_url) and p_url not in pdf_results_by_url:
                            pdf_results_by_url[p_url] = {
                                "title": item.get("title", ""),
                                "url": p_url,
                                "domain": extract_domain(p_url),
                                "snippet": item.get("description", ""),
                                "is_pdf": True,
                                "query_used": pdf_query,
                                "submitted_passage": query,
                            }

    # Verify and compare candidate sources
    processed_web = []
    for url, data in web_results_by_url.items():
        extracted_text = None
        verify_status = "Page retrieval skipped"
        if verify_pages:
            extracted_text, verify_status = safe_fetch_page_text(url, timeout=3)

        score, match_type, is_verified, evidence = calculate_evidence_similarity(
            submitted_passage=data["submitted_passage"],
            candidate_text=extracted_text,
            snippet=data["snippet"],
        )

        processed_web.append({
            "title": data["title"],
            "url": data["url"],
            "domain": data["domain"],
            "snippet": data["snippet"],
            "query_used": data["query_used"],
            "submitted_passage": data["submitted_passage"],
            "similarity_score": score,
            "match_type": match_type,
            "is_verified": is_verified,
            "verification_status": verify_status,
            "matching_evidence": evidence,
            "is_pdf": False,
        })

    processed_pdf = []
    for url, data in pdf_results_by_url.items():
        extracted_text = None
        verify_status = "PDF retrieval skipped"
        if verify_pages:
            extracted_text, verify_status = safe_fetch_page_text(url, timeout=4)

        score, match_type, is_verified, evidence = calculate_evidence_similarity(
            submitted_passage=data["submitted_passage"],
            candidate_text=extracted_text,
            snippet=data["snippet"],
        )

        processed_pdf.append({
            "title": data["title"] or f"Public PDF Document ({data['domain']})",
            "url": data["url"],
            "domain": data["domain"],
            "snippet": data["snippet"],
            "query_used": data["query_used"],
            "submitted_passage": data["submitted_passage"],
            "similarity_score": score,
            "match_type": match_type,
            "is_verified": is_verified,
            "verification_status": verify_status,
            "matching_evidence": evidence,
            "is_pdf": True,
        })

    # Sort descending by similarity score
    processed_web.sort(key=lambda x: x["similarity_score"], reverse=True)
    processed_pdf.sort(key=lambda x: x["similarity_score"], reverse=True)

    verified_count = sum(1 for w in processed_web if w["is_verified"]) + sum(1 for p in processed_pdf if p["is_verified"])
    highest_sim = max(
        [w["similarity_score"] for w in processed_web] +
        [p["similarity_score"] for p in processed_pdf] +
        [0.0]
    )

    status_msg = f"Completed online check using {len(queries)} distinctive excerpt queries."
    if errors_encountered:
        status_msg += f" Note: {errors_encountered[0]}"

    return {
        "is_configured": True,
        "api_key_present": True,
        "queries_run": queries,
        "web_matches": processed_web,
        "pdf_candidates": processed_pdf,
        "summary": {
            "total_sources_found": len(processed_web) + len(processed_pdf),
            "verified_matches_count": verified_count,
            "candidate_sources_count": (len(processed_web) + len(processed_pdf)) - verified_count,
            "highest_online_similarity": highest_sim,
        },
        "status_message": status_msg,
    }
