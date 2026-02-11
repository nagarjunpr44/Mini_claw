"""
Travel routes for web UI.

Provides endpoints for viewing trip details, booking flights/hotels,
and managing travel plans.
"""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


router = APIRouter(prefix="/travel", tags=["travel"])

# Initialize templates (adjust path as needed)
# templates = Jinja2Templates(directory="web_ui/templates")


class TripDetails(BaseModel):
    """Trip details model."""
    trip_id: str
    origin: str
    destination: str
    departure_date: str
    return_date: Optional[str] = None
    flights: List[Dict[str, Any]] = []
    hotels: List[Dict[str, Any]] = []
    total_cost: float = 0.0
    created_at: datetime


# In-memory trip storage (replace with database in production)
trips_db: Dict[str, TripDetails] = {}


@router.get("/", response_class=HTMLResponse)
async def travel_home(request: Request):
    """Travel home page - search and plan trips."""
    # For now, return a simple HTML page
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>MiniClaw Travel</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 20px;
            }
            .container {
                background: white;
                border-radius: 20px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                padding: 40px;
                max-width: 600px;
                width: 100%;
            }
            h1 {
                color: #667eea;
                margin-bottom: 10px;
                font-size: 32px;
            }
            .subtitle {
                color: #666;
                margin-bottom: 30px;
            }
            .feature {
                background: #f8f9fa;
                border-radius: 12px;
                padding: 20px;
                margin-bottom: 15px;
            }
            .feature h3 {
                color: #667eea;
                margin-bottom: 8px;
                font-size: 18px;
            }
            .feature p {
                color: #666;
                line-height: 1.6;
            }
            .emoji {
                font-size: 32px;
                margin-bottom: 10px;
            }
            .cta {
                background: #667eea;
                color: white;
                border: none;
                border-radius: 12px;
                padding: 15px 30px;
                font-size: 16px;
                font-weight: 600;
                cursor: pointer;
                width: 100%;
                margin-top: 20px;
            }
            .cta:hover {
                background: #5568d3;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🧳 MiniClaw Travel</h1>
            <p class="subtitle">AI-powered travel planning and booking</p>
            
            <div class="feature">
                <div class="emoji">✈️</div>
                <h3>Smart Flight Search</h3>
                <p>Find the best flights with AI-powered recommendations based on your preferences and budget.</p>
            </div>
            
            <div class="feature">
                <div class="emoji">🏨</div>
                <h3>Hotel Discovery</h3>
                <p>Discover perfect accommodations with personalized suggestions and real-time availability.</p>
            </div>
            
            <div class="feature">
                <div class="emoji">🌤️</div>
                <h3>Weather Insights</h3>
                <p>Get weather forecasts for your destination to plan the perfect trip.</p>
            </div>
            
            <button class="cta" onclick="openTelegram()">
                📱 Start Planning in Telegram
            </button>
        </div>
        
        <script>
            function openTelegram() {
                // Replace with your actual bot username
                window.open('https://t.me/YourBotUsername', '_blank');
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@router.get("/trip/{trip_id}", response_class=HTMLResponse)
async def view_trip(trip_id: str, request: Request):
    """View trip details."""
    # Check if trip exists
    if trip_id not in trips_db:
        # Return placeholder for demo
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Trip Details - {trip_id}</title>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: #f5f5f5;
                    padding: 20px;
                }}
                .container {{
                    max-width: 800px;
                    margin: 0 auto;
                    background: white;
                    border-radius: 12px;
                    padding: 30px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }}
                h1 {{ color: #667eea; margin-bottom: 20px; }}
                .info {{ background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0; }}
                .back-btn {{
                    background: #667eea;
                    color: white;
                    border: none;
                    padding: 12px 24px;
                    border-radius: 8px;
                    cursor: pointer;
                    font-size: 16px;
                }}
                .back-btn:hover {{ background: #5568d3; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🧳 Trip Details</h1>
                <div class="info">
                    <p><strong>Trip ID:</strong> {trip_id}</p>
                    <p style="margin-top: 10px;">This is a placeholder page. Trip details will be populated when you book a trip through the Telegram bot.</p>
                </div>
                <button class="back-btn" onclick="window.location.href='/travel'">
                    ← Back to Travel Home
                </button>
            </div>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content)
    
    trip = trips_db[trip_id]
    # Return trip details (implement full template later)
    return HTMLResponse(content=f"Trip {trip_id} details coming soon!")


@router.get("/flights", response_class=HTMLResponse)
async def flights_page(request: Request):
    """Flight search and booking page."""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Flight Search - MiniClaw Travel</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: #f5f5f5;
                padding: 20px;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
                background: white;
                border-radius: 12px;
                padding: 30px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            h1 { color: #667eea; margin-bottom: 20px; }
            p { color: #666; line-height: 1.6; }
            .telegram-btn {
                background: #0088cc;
                color: white;
                border: none;
                padding: 15px 30px;
                border-radius: 8px;
                cursor: pointer;
                font-size: 16px;
                margin-top: 20px;
            }
            .telegram-btn:hover { background: #0077b3; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>✈️ Flight Search</h1>
            <p>
                Use the Telegram bot to search for flights with natural language:
            </p>
            <ul style="margin: 20px 0; padding-left: 30px; color: #666;">
                <li style="margin: 10px 0;">"Find flights from LAX to JFK on March 15"</li>
                <li style="margin: 10px 0;">"Show me cheap flights to Paris next week"</li>
                <li style="margin: 10px 0;">"Book a round trip to Tokyo in April"</li>
            </ul>
            <button class="telegram-btn" onclick="window.open('https://t.me/YourBotUsername', '_blank')">
                Open in Telegram
            </button>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@router.get("/hotels", response_class=HTMLResponse)
async def hotels_page(request: Request):
    """Hotel search and booking page."""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Hotel Search - MiniClaw Travel</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: #f5f5f5;
                padding: 20px;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
                background: white;
                border-radius: 12px;
                padding: 30px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            h1 { color: #667eea; margin-bottom: 20px; }
            p { color: #666; line-height: 1.6; }
            .telegram-btn {
                background: #0088cc;
                color: white;
                border: none;
                padding: 15px 30px;
                border-radius: 8px;
                cursor: pointer;
                font-size: 16px;
                margin-top: 20px;
            }
            .telegram-btn:hover { background: #0077b3; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🏨 Hotel Search</h1>
            <p>
                Use the Telegram bot to find hotels with AI assistance:
            </p>
            <ul style="margin: 20px 0; padding-left: 30px; color: #666;">
                <li style="margin: 10px 0;">"Find hotels in NYC for next weekend"</li>
                <li style="margin: 10px 0;">"Show me 4-star hotels in London under $200/night"</li>
                <li style="margin: 10px 0;">"Book a hotel near Times Square"</li>
            </ul>
            <button class="telegram-btn" onclick="window.open('https://t.me/YourBotUsername', '_blank')">
                Open in Telegram
            </button>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@router.post("/trip")
async def save_trip(trip: TripDetails):
    """Save a trip to the database."""
    trips_db[trip.trip_id] = trip
    return {"success": True, "trip_id": trip.trip_id}


@router.get("/trip/{trip_id}/json")
async def get_trip_json(trip_id: str):
    """Get trip details as JSON."""
    if trip_id not in trips_db:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    return trips_db[trip_id]
