"""
Web search skill using Serper API.

Provides semantic web search with results including title, URL, snippet, and score.
"""

import logging
from typing import Optional

import httpx
from pydantic import BaseModel, Field

from core.skills.base_skill import BaseSkill, SkillContext

logger = logging.getLogger(__name__)


class SearchInput(BaseModel):
    """Input schema for web search."""

    query: str = Field(..., description="Search query")
    num_results: int = Field(default=5, ge=1, le=10, description="Number of results to return")


class WebSearchSkill(BaseSkill):
    """
    Search the web using Serper API.

    Returns structured results with titles, URLs, snippets, and relevance scores.
    """

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return "Search the web for information using a search engine. Returns titles, URLs, and snippets."

    @property
    def category(self) -> str:
        return "web"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def input_schema(self) -> type[BaseModel]:
        return SearchInput

    async def execute(self, params: dict, context: SkillContext) -> dict:
        """Execute web search."""
        query = params["query"]
        num_results = params.get("num_results", 5)

        # Check for API key
        api_key = context.settings.serper_api_key
        if not api_key:
            # Fallback to mock results if no API key
            logger.warning("No Serper API key configured, returning mock results")
            return {
                "success": True,
                "result": {
                    "query": query,
                    "results": [
                        {
                            "title": f"Mock Result for: {query}",
                            "url": f"https://example.com/search?q={query}",
                            "snippet": f"This is a mock search result. Configure SERPER_API_KEY to use real search.",
                            "score": 0.95,
                        }
                    ],
                },
            }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    "https://google.serper.dev/search",
                    headers={
                        "X-API-KEY": api_key,
                        "Content-Type": "application/json",
                    },
                    json={
                        "q": query,
                        "num": num_results,
                    },
                )

                response.raise_for_status()
                data = response.json()

                # Parse results
                results = []
                for item in data.get("organic", [])[:num_results]:
                    results.append(
                        {
                            "title": item.get("title", ""),
                            "url": item.get("link", ""),
                            "snippet": item.get("snippet", ""),
                            "score": item.get("position", 0),
                        }
                    )

                logger.info(f"Web search completed: {len(results)} results for '{query}'")

                return {
                    "success": True,
                    "result": {
                        "query": query,
                        "results": results,
                    },
                }

        except httpx.HTTPError as e:
            logger.error(f"Web search HTTP error: {e}")
            return {
                "success": False,
                "result": None,
                "error": f"Search API error: {e}",
            }
        except Exception as e:
            logger.error(f"Web search failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
