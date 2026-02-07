"""
Browser automation skill using Playwright.

Provides advanced web interactions: navigation, screenshots, clicking, form filling.
(Requires Playwright installed: playwright install)
"""

import logging
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

from core.skills.base_skill import BaseSkill, SkillContext

logger = logging.getLogger(__name__)


class BrowserInput(BaseModel):
    """Input schema for browser automation."""

    action: str = Field(
        ..., description="Action to perform: 'navigate', 'screenshot', 'click', 'type'"
    )
    url: str = Field(..., description="URL to navigate to")
    selector: Optional[str] = Field(default=None, description="CSS selector for click/type actions")
    text: Optional[str] = Field(default=None, description="Text to type (for 'type' action)")
    screenshot_path: Optional[str] = Field(
        default=None, description="Path to save screenshot (for 'screenshot' action)"
    )


class BrowserSkill(BaseSkill):
    """
    Automate browser interactions using Playwright.

    Supports navigation, screenshots, clicking elements, and form filling.
    Requires Playwright to be installed.
    """

    @property
    def name(self) -> str:
        return "browser_automation"

    @property
    def description(self) -> str:
        return "Automate browser actions like navigation, taking screenshots, clicking buttons, and filling forms."

    @property
    def category(self) -> str:
        return "web"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def input_schema(self) -> type[BaseModel]:
        return BrowserInput

    async def execute(self, params: dict, context: SkillContext) -> dict:
        """Execute browser automation."""
        action = params["action"]
        url = params["url"]

        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                # Launch browser (headless)
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                # Navigate to URL
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)

                result_data = {"action": action, "url": url}

                if action == "navigate":
                    # Just navigate and get page title
                    title = await page.title()
                    result_data["title"] = title
                    result_data["success"] = True

                elif action == "screenshot":
                    # Take screenshot
                    screenshot_path = params.get("screenshot_path")
                    if not screenshot_path:
                        # Default path
                        screenshot_path = str(
                            context.settings.workspace_dir / f"screenshot_{context.session_key}.png"
                        )

                    await page.screenshot(path=screenshot_path, full_page=True)
                    result_data["screenshot_path"] = screenshot_path
                    result_data["success"] = True

                elif action == "click":
                    # Click element
                    selector = params.get("selector")
                    if not selector:
                        await browser.close()
                        return {
                            "success": False,
                            "result": None,
                            "error": "selector is required for click action",
                        }

                    await page.click(selector, timeout=5000)
                    result_data["clicked"] = selector
                    result_data["success"] = True

                elif action == "type":
                    # Type text into element
                    selector = params.get("selector")
                    text = params.get("text")

                    if not selector or not text:
                        await browser.close()
                        return {
                            "success": False,
                            "result": None,
                            "error": "selector and text are required for type action",
                        }

                    await page.fill(selector, text)
                    result_data["typed"] = text
                    result_data["selector"] = selector
                    result_data["success"] = True

                else:
                    await browser.close()
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Unknown action: {action}",
                    }

                await browser.close()

                logger.info(f"Browser automation completed: {action} on {url}")

                return {
                    "success": True,
                    "result": result_data,
                }

        except ImportError:
            logger.error("Playwright not installed")
            return {
                "success": False,
                "result": None,
                "error": "Playwright not installed. Run: playwright install",
            }
        except Exception as e:
            logger.error(f"Browser automation failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
