"""Live Wikipedia retrieval using Groq for query generation.
Historical retrieval.py remains unchanged for reproducible evaluation.
"""

import time
import random
import requests

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from groq_provider import ask_ai
API_URL = "https://en.wikipedia.org/w/api.php"

HEADERS = {
    "User-Agent": (
        "VeritasAIStudentResearch/0.2 "
        "(educational fact-checking research)"
    )
}


def wikipedia_request(params, max_attempts=5):
    """Request Wikipedia data with retry handling."""

    for attempt in range(max_attempts):
        try:
            response = requests.get(
                API_URL,
                params=params,
                headers=HEADERS,
                timeout=20
            )

            if response.status_code in (429, 500, 502, 503, 504):
                if attempt == max_attempts - 1:
                    response.raise_for_status()

                # Prefer server-provided retry delays.
                retry_after = response.headers.get("Retry-After")
                delay = None

                if retry_after:
                    try:
                        delay = max(0, float(retry_after))
                    except ValueError:
                        try:
                            retry_time = parsedate_to_datetime(
                                retry_after
                            )
                            now = datetime.now(timezone.utc)
                            delay = max(
                                0,
                                (retry_time - now).total_seconds()
                            )
                        except (ValueError, TypeError):
                            pass

                if delay is None:
                    delay = min(60, 2 ** (attempt + 1))
                    delay += random.uniform(0, 1)

                print(
                    f"Wikipedia temporarily unavailable. "
                    f"Retrying in {delay:.1f} seconds..."
                )

                time.sleep(delay)
                continue

            response.raise_for_status()
            return response.json()

        except (requests.Timeout, requests.ConnectionError):
            if attempt == max_attempts - 1:
                raise

            delay = min(60, 2 ** (attempt + 1))
            time.sleep(delay)

    raise RuntimeError("Wikipedia request failed after retries.")


def generate_search_query(claim):
    """Generate an entity-focused Wikipedia search with Groq, not OpenAI."""
    query = ask_ai(
        "Generate a concise Wikipedia search query for the main entity "
        "or topic in this claim. Remove potentially disputed dates "
        "and numbers. Return only the search query, without commentary.",
        claim,
    ).strip().strip('"')
    if not query:
        raise RuntimeError("Groq returned an empty Wikipedia search query.")
    return query


def retrieve_evidence(claim):
    print("\nGenerating search query...")

    search_query = generate_search_query(claim)

    print("Search query:", search_query)

    search_data = wikipedia_request({
        "action": "query",
        "list": "search",
        "srsearch": search_query,
        "srlimit": 3,
        "format": "json"
    })

    results = search_data.get("query", {}).get("search", [])

    if not results:
        return []

    # Retrieve all selected page extracts in one API request.
    titles = [result["title"] for result in results]

    page_data = wikipedia_request({
        "action": "query",
        "prop": "extracts",
        "titles": "|".join(titles),
        "exintro": True,
        "explaintext": True,
        "format": "json",
        "formatversion": 2
    })

    pages = page_data.get("query", {}).get("pages", [])

    page_lookup = {
        page["title"]: page.get("extract", "")
        for page in pages
    }

    evidence = []

    for title in titles:
        passage = page_lookup.get(title, "")

        if not passage:
            continue

        url = (
            "https://en.wikipedia.org/wiki/"
            + requests.utils.quote(title.replace(" ", "_"))
        )

        evidence.append({
            "title": title,
            "text": passage[:2000],
            "url": url
        })

    return evidence


if __name__ == "__main__":
    claim = input("Enter a factual claim: ").strip()

    if claim:
        try:
            evidence = retrieve_evidence(claim)

            for index, item in enumerate(evidence, start=1):
                print(f"\n[{index}] {item['title']}")
                print(item["text"])
                print(item["url"])

            if not evidence:
                print("No evidence retrieved.")

        except Exception as error:
            print("Retrieval failed:", error)
