"""
Currency Converter Skill.

Convert between currencies for travel budgeting.
"""

from typing import Any, Dict

from core.skills.base_skill import BaseSkill, SkillContext
from core.mcp.client import MCPTravelClient


class CurrencyConverterSkill(BaseSkill):
    """Convert between currencies."""
    
    _mcp_client: MCPTravelClient = None
    
    @property
    def name(self) -> str:
        return "currency_convert"
    
    @property
    def description(self) -> str:
        return "Convert currency amounts for travel budgeting"
    
    @property
    def category(self) -> str:
        return "travel"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """JSON schema for currency conversion parameters."""
        return {
            "type": "object",
            "properties": {
                "amount": {
                    "type": "number",
                    "description": "Amount to convert"
                },
                "from_currency": {
                    "type": "string",
                    "description": "Source currency code (e.g., 'USD', 'EUR')"
                },
                "to_currency": {
                    "type": "string",
                    "description": "Target currency code (e.g., 'USD', 'EUR')"
                }
            },
            "required": ["amount", "from_currency", "to_currency"]
        }
    
    async def execute(self, params: dict, context: SkillContext) -> Dict[str, Any]:
        """Execute currency conversion."""
        try:
            # Initialize MCP client lazily
            if not CurrencyConverterSkill._mcp_client:
                amadeus_key = getattr(context.settings, 'amadeus_api_key', None)
                amadeus_secret = getattr(context.settings, 'amadeus_api_secret', None)
                CurrencyConverterSkill._mcp_client = MCPTravelClient(amadeus_key, amadeus_secret)
                await CurrencyConverterSkill._mcp_client.initialize()
            
            # Extract parameters
            amount = params.get('amount')
            from_currency = params.get('from_currency', '').upper()
            to_currency = params.get('to_currency', '').upper()
            
            if amount is None or not from_currency or not to_currency:
                return {
                    'success': False,
                    'error': 'Missing required parameters: amount, from_currency, to_currency'
                }
            
            # Convert currency using MCP client
            result = await CurrencyConverterSkill._mcp_client.convert_currency(
                amount=float(amount),
                from_currency=from_currency,
                to_currency=to_currency
            )
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to convert currency'
            }
