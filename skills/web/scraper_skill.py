"""
Web scraping skill using httpx and BeautifulSoup.

Fetches and extracts text content from web pages, with optional conversion to markdown.
"""

import logging

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field

from core.skills.base_skill import BaseSkill, SkillContext

logger = logging.getLogger(__name__)


class ScraperInput(BaseModel):
    """Input schema for web scraping."""

    url: str = Field(..., description="URL to scrape")
    selector: str = Field(
        default="body", description="CSS selector to extract (default: body for full page)"
    )
    format: str = Field(
        default="text", description="Output format: 'text' or 'markdown'"
    )


class WebScraperSkill(BaseSkill):
    """
    Scrape and extract text content from web pages.

    Supports CSS selectors for targeted extraction and markdown conversion.
    """

    @property
    def name(self) -> str:
        return "web_scraper"

    @property
    def description(self) -> str:
        return "Scrape text content from a web page using a URL. Can extract specific elements using CSS selectors."

    @property
    def category(self) -> str:
        return "web"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def input_schema(self) -> type[BaseModel]:
        return ScraperInput

    def _html_to_markdown(self, soup: BeautifulSoup) -> str:
        """Convert HTML to simple markdown."""
        # Simple conversion: headings, links, paragraphs
        text_parts = []

        for element in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "a", "li"]):
            if element.name == "h1":
                text_parts.append(f"\n# {element.get_text().strip()}\n")
            elif element.name == "h2":
                text_parts.append(f"\n## {element.get_text().strip()}\n")
            elif element.name == "h3":
                text_parts.append(f"\n### {element.get_text().strip()}\n")
            elif element.name == "p":
                text_parts.append(f"{element.get_text().strip()}\n")
            elif element.name == "a":
                href = element.get("href", "")
                text = element.get_text().strip()
                if href and text:
                    text_parts.append(f"[{text}]({href})")
            elif element.name == "li":
                text_parts.append(f"- {element.get_text().strip()}\n")

        return "\n".join(text_parts)

    async def execute(self, params: dict, context: SkillContext) -> dict:
        """Execute web scraping."""
        url = params["url"]
        selector = params.get("selector", "body")
        output_format = params.get("format", "text")

        try:
            # Fetch page
            async with httpx.AsyncClient(
                timeout=15.0,
                follow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0 (compatible; MiniClaw/1.0)"},
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

                # Parse HTML
                soup = BeautifulSoup(response.text, "lxml")

                # Extract specific element or full body
                if selector and selector != "body":
                    element = soup.select_one(selector)
                    if not element:
                        return {
                            "success": False,
                            "result": None,
                            "error": f"Selector '{selector}' not found on page",
                        }
                    content_soup = element
                else:
                    content_soup = soup.body or soup

                # Format output
                if output_format == "markdown":
                    content = self._html_to_markdown(content_soup)
                else:
                    # Plain text
                    content = content_soup.get_text(separator="\n", strip=True)

                # Truncate if too long
                max_length = 10000
                if len(content) > max_length:
                    content = content[:max_length] + "\n\n[... truncated ...]"

                logger.info(f"Scraped {len(content)} characters from {url}")

                return {
                    "success": True,
                    "result": {
                        "url": url,
                        "content": content,
                        "length": len(content),
                    },
                }

        except httpx.HTTPError as e:
            logger.error(f"HTTP error scraping {url}: {e}")
            return {
                "success": False,
                "result": None,
                "error": f"Failed to fetch page: {e}",
            }
        except Exception as e:
            logger.error(f"Scraping failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
