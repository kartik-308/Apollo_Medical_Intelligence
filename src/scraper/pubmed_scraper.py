"""
PubMed scraper using NCBI E-utilities public API.
No API key required for basic usage (up to 3 requests/sec).
"""

import requests
import logging
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

logger = logging.getLogger(__name__)

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
HEADERS = {"User-Agent": "apollo-prototype:v1.0 (research tool)"}


@dataclass
class PubMedArticle:
    """Data structure for a PubMed article."""
    id: str
    title: str
    content: str       # abstract
    url: str
    timestamp: datetime
    authors: str
    journal: str
    source: str = "pubmed"


class PubMedScraper:
    """
    Fetches PubMed abstracts via NCBI E-utilities (free, no key needed).
    Rate limit: 3 requests/sec without API key.
    """

    def __init__(self):
        self.request_interval = 0.4  # stay under 3 req/sec
        self._last_request = 0.0

    def _get(self, endpoint: str, params: dict) -> Optional[requests.Response]:
        """Rate-limited GET request."""
        elapsed = time.time() - self._last_request
        if elapsed < self.request_interval:
            time.sleep(self.request_interval - elapsed)
        try:
            resp = requests.get(f"{BASE_URL}/{endpoint}", params=params,
                                headers=HEADERS, timeout=10)
            self._last_request = time.time()
            if resp.status_code == 200:
                return resp
            logger.warning(f"PubMed returned {resp.status_code}")
            return None
        except Exception as e:
            logger.error(f"PubMed request failed: {e}")
            return None

    def search_ids(self, condition: str, limit: int) -> List[str]:
        """Search PubMed and return a list of PMIDs."""
        params = {
            "db": "pubmed",
            "term": f"{condition}[Title/Abstract] AND (treatment OR therapy OR side effects)",
            "retmax": limit,
            "retmode": "json",
            "sort": "relevance"
        }
        resp = self._get("esearch.fcgi", params)
        if not resp:
            return []
        try:
            return resp.json().get("esearchresult", {}).get("idlist", [])
        except Exception as e:
            logger.error(f"Failed to parse PubMed search results: {e}")
            return []

    def fetch_abstracts(self, pmids: List[str]) -> List[PubMedArticle]:
        """Fetch article details for a list of PMIDs."""
        if not pmids:
            return []

        params = {
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "xml",
            "rettype": "abstract"
        }
        resp = self._get("efetch.fcgi", params)
        if not resp:
            return []

        return self._parse_xml(resp.text)

    def _parse_xml(self, xml_text: str) -> List[PubMedArticle]:
        """Parse PubMed XML response into PubMedArticle objects."""
        articles = []
        try:
            root = ET.fromstring(xml_text)
            for article in root.findall(".//PubmedArticle"):
                try:
                    pmid = article.findtext(".//PMID", "")
                    title = article.findtext(".//ArticleTitle", "").strip()

                    # Concatenate all AbstractText sections
                    abstract_parts = [
                        el.text or "" for el in article.findall(".//AbstractText")
                    ]
                    abstract = " ".join(abstract_parts).strip()

                    if not abstract:
                        continue  # skip articles with no abstract

                    # Authors
                    last_names = [
                        el.findtext("LastName", "") for el in article.findall(".//Author")
                    ]
                    authors = ", ".join(filter(None, last_names[:3]))
                    if len(last_names) > 3:
                        authors += " et al."

                    journal = article.findtext(".//Journal/Title", "Unknown Journal")

                    # Publication date
                    year = article.findtext(".//PubDate/Year", "2000")
                    try:
                        pub_date = datetime(int(year), 1, 1)
                    except ValueError:
                        pub_date = datetime(2000, 1, 1)

                    articles.append(PubMedArticle(
                        id=f"pubmed_{pmid}",
                        title=title,
                        content=abstract,
                        url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                        timestamp=pub_date,
                        authors=authors,
                        journal=journal
                    ))
                except Exception as e:
                    logger.error(f"Error parsing article: {e}")
                    continue
        except ET.ParseError as e:
            logger.error(f"XML parse error: {e}")

        return articles

    def fetch_articles(self, condition: str, limit: int = 50) -> List[PubMedArticle]:
        """
        Main entry point — search and fetch PubMed articles for a condition.

        Args:
            condition: Medical condition to search for
            limit: Max number of articles to fetch

        Returns:
            List of PubMedArticle objects
        """
        logger.info(f"Fetching up to {limit} PubMed articles for: {condition}")
        pmids = self.search_ids(condition, limit)
        if not pmids:
            logger.warning(f"No PubMed results for: {condition}")
            return []

        articles = self.fetch_abstracts(pmids)
        logger.info(f"Fetched {len(articles)} PubMed articles for {condition}")
        return articles
