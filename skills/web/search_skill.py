"""
Web search skill using Tavily API.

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
    Search the web using Tavily API.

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

        # Try Tavily first, fallback to Serper
        tavily_key = getattr(context.settings, "tavily_api_key", None)
        serper_key = getattr(context.settings, "serper_api_key", None)
        
        if tavily_key:
            return await self._search_tavily(query, num_results, tavily_key, context)
        elif serper_key:
            return await self._search_serper(query, num_results, serper_key, context)
        else:
            # Fallback to mock results if no API key
            logger.warning("No Tavily or Serper API key configured, returning mock results")
            return {
                "success": True,
                "result": {
                    "query": query,
                    "results": [
                        {
                            "title": f"Mock Result for: {query}",
                            "url": f"https://example.com/search?q={query}",
                            "snippet": f"This is a mock search result. Configure TAVILY_API_KEY or SERPER_API_KEY to use real search.",
                            "score": 0.95,
                        }
                    ],
                },
            }

    async def _search_tavily(self, query: str, num_results: int, api_key: str, context: SkillContext) -> dict:
        """Search using Tavily API."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    "https://api.tavily.com/search",
                    headers={
                        "Content-Type": "application/json",
                    },
                    json={
                        "api_key": api_key,
                        "query": query,
                        "max_results": num_results,
                        "search_depth": "basic",
                        "include_answer": False,
                        "include_raw_content": False,
                    },
                )

                response.raise_for_status()
                data = response.json()

                # Parse results
                results = []
                for idx, item in enumerate(data.get("results", [])[:num_results]):
                    results.append(
                        {
                            "title": item.get("title", ""),
                            "url": item.get("url", ""),
                            "snippet": item.get("content", ""),
                            "score": item.get("score", 1.0 - (idx * 0.1)),
                        }
                    )

                logger.info(f"Tavily search completed: {len(results)} results for '{query}'")

                return {
                    "success": True,
                    "result": {
                        "query": query,
                        "results": results,
                    },
                }

        except httpx.HTTPError as e:
            logger.error(f"Tavily search HTTP error: {e}")
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }

    async def _search_serper(self, query: str, num_results: int, api_key: str, context: SkillContext) -> dict:
        """Search using Serper API."""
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

                logger.info(f"Serper search completed: {len(results)} results for '{query}'")

                return {
                    "success": True,
                    "result": {
                        "query": query,
                        "results": results,
                    },
                }

        except httpx.HTTPError as e:
            logger.error(f"Serper search HTTP error: {e}")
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
