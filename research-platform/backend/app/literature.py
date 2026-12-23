import re

import httpx


def search(query: str, rows: int = 5) -> list[dict]:
    """Real records from Crossref. Returns [] on failure; nothing is ever made up."""
    try:
        res = httpx.get("https://api.crossref.org/works",
                        params={"query": query, "rows": rows}, timeout=20)
        res.raise_for_status()
        items = res.json()["message"]["items"]
    except (httpx.HTTPError, KeyError, ValueError):
        return []
    return [{"title": i["title"][0], "doi": i["DOI"],
             "year": (i.get("issued", {}).get("date-parts") or [[None]])[0][0],
             "abstract": re.sub("<[^>]+>", "", i.get("abstract", ""))[:1200]}
            for i in items if i.get("title") and i.get("DOI")]
