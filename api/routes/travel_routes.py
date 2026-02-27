"""
Travel routes for web UI.

Provides endpoints for viewing trip details, booking flights/hotels,
and managing travel plans.
"""

from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

from core.database.connection import DatabaseConnection
from core.database.trip_repository import TripRepository
from core.booking.mock_booking_engine import MockBookingEngine
from core.notifications.notification_manager import NotificationManager
from config.settings import Settings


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


# New Pydantic models for trip planning endpoints
class TripPlanRequest(BaseModel):
    """Request model for creating a new trip plan."""
    user_id: str
    session_key: str
    destination: str
    origin: Optional[str] = None
    start_date: str  # YYYY-MM-DD format
    end_date: str    # YYYY-MM-DD format
    budget: Optional[float] = None
    travelers: int = 1
    interests: List[str] = []
    preferences: Dict[str, Any] = {}


class FlightBookingRequest(BaseModel):
    """Request model for flight booking."""
    trip_id: int
    origin: str
    destination: str
    departure_date: str
    return_date: Optional[str] = None
    passengers: int = 1
    cabin_class: str = "ECONOMY"
    airline: Optional[str] = None
    flight_number: Optional[str] = None
    price: float


class HotelBookingRequest(BaseModel):
    """Request model for hotel booking."""
    trip_id: int
    hotel_name: str
    location: str
    check_in: str
    check_out: str
    guests: int
    room_type: str = "STANDARD"
    price_per_night: float


class ItineraryRequest(BaseModel):
    """Request model for saving itinerary."""
    trip_id: int
    day_number: int
    date: str
    activities: List[Dict[str, Any]]
    notes: Optional[str] = None


# Dependency to get database connection
def get_db():
    db = DatabaseConnection()
    return db


def get_trip_repository(db: DatabaseConnection = Depends(get_db)):
    return TripRepository(db)


@router.post("/plan")
async def create_trip_plan(
    request: TripPlanRequest,
    trip_repo: TripRepository = Depends(get_trip_repository)
):
    """
    Create a new trip plan.
    
    This endpoint initializes a new trip with basic details.
    The client can then call other endpoints to add flights, hotels, and itineraries.
    """
    try:
        # Create trip in database
        trip_data = {
            'user_id': request.user_id,
            'session_key': request.session_key,
            'destination': request.destination,
            'origin': request.origin,
            'start_date': request.start_date,
            'end_date': request.end_date,
            'budget': request.budget,
            'travelers': request.travelers,
            'preferences': {
                'interests': request.interests,
                **request.preferences
            }
        }
        
        trip_id = await trip_repo.create_trip(trip_data)
        
        return JSONResponse({
            'success': True,
            'trip_id': trip_id,
            'message': f'Trip plan created for {request.destination}',
            'data': {
                'trip_id': trip_id,
                'destination': request.destination,
                'dates': f"{request.start_date} to {request.end_date}",
                'travelers': request.travelers
            }
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create trip plan: {str(e)}")


@router.get("/trips/{user_id}")
async def get_user_trips(
    user_id: str,
    trip_repo: TripRepository = Depends(get_trip_repository)
):
    """Get all trips for a specific user."""
    try:
        trips = await trip_repo.get_user_trips(user_id)
        
        return JSONResponse({
            'success': True,
            'count': len(trips),
            'trips': trips
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve trips: {str(e)}")


@router.post("/trip/{trip_id}/book/flight")
async def book_flight(
    trip_id: int,
    request: FlightBookingRequest,
    trip_repo: TripRepository = Depends(get_trip_repository)
):
    """Book a flight for a trip."""
    try:
        # Initialize booking engine
        booking_engine = MockBookingEngine()
        
        # Execute booking
        result = await booking_engine.book_flight(
            origin=request.origin,
            destination=request.destination,
            departure_date=request.departure_date,
            return_date=request.return_date,
            passengers=request.passengers,
            cabin_class=request.cabin_class,
            price=request.price
        )
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.message)
        
        # Save booking to database
        booking_data = {
            'trip_id': trip_id,
            'confirmation_number': result.confirmation_number,
            'airline': request.airline or 'Mock Airlines',
            'flight_number': request.flight_number or 'MA123',
            'origin': request.origin,
            'destination': request.destination,
            'departure_date': request.departure_date,
            'return_date': request.return_date,
            'passengers': request.passengers,
            'cabin_class': request.cabin_class,
            'price': result.total_price,
            'booking_details': result.details
        }
        
        booking_id = await trip_repo.save_flight_booking(booking_data)
        
        return JSONResponse({
            'success': True,
            'booking_id': booking_id,
            'confirmation_number': result.confirmation_number,
            'total_price': result.total_price,
            'message': result.message
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Flight booking failed: {str(e)}")


@router.post("/trip/{trip_id}/book/hotel")
async def book_hotel(
    trip_id: int,
    request: HotelBookingRequest,
    trip_repo: TripRepository = Depends(get_trip_repository)
):
    """Book a hotel for a trip."""
    try:
        # Initialize booking engine
        booking_engine = MockBookingEngine()
        
        # Execute booking
        result = await booking_engine.book_hotel(
            hotel_name=request.hotel_name,
            location=request.location,
            check_in=request.check_in,
            check_out=request.check_out,
            guests=request.guests,
            room_type=request.room_type,
            price_per_night=request.price_per_night
        )
        
        if not result.success:
            raise HTTPException(status_code=400, detail=result.message)
        
        # Save booking to database
        booking_data = {
            'trip_id': trip_id,
            'confirmation_number': result.confirmation_number,
            'hotel_name': request.hotel_name,
            'location': request.location,
            'check_in_date': request.check_in,
            'check_out_date': request.check_out,
            'guests': request.guests,
            'room_type': request.room_type,
            'price_per_night': request.price_per_night,
            'total_price': result.total_price,
            'booking_details': result.details
        }
        
        booking_id = await trip_repo.save_hotel_booking(booking_data)
        
        return JSONResponse({
            'success': True,
            'booking_id': booking_id,
            'confirmation_number': result.confirmation_number,
            'total_price': result.total_price,
            'message': result.message
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Hotel booking failed: {str(e)}")


@router.get("/trip/{trip_id}/itinerary")
async def get_trip_itinerary(
    trip_id: int,
    trip_repo: TripRepository = Depends(get_trip_repository)
):
    """Get itinerary for a specific trip."""
    try:
        itinerary_items = await trip_repo.get_trip_itinerary(trip_id)
        
        return JSONResponse({
            'success': True,
            'trip_id': trip_id,
            'count': len(itinerary_items),
            'itinerary': itinerary_items
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve itinerary: {str(e)}")


@router.post("/trip/{trip_id}/itinerary")
async def save_itinerary(
    trip_id: int,
    request: ItineraryRequest,
    trip_repo: TripRepository = Depends(get_trip_repository)
):
    """Save or update itinerary for a trip."""
    try:
        itinerary_data = {
            'trip_id': trip_id,
            'day_number': request.day_number,
            'date': request.date,
            'activities': request.activities,
            'notes': request.notes or ''
        }
        
        itinerary_id = await trip_repo.save_itinerary(itinerary_data)
        
        return JSONResponse({
            'success': True,
            'itinerary_id': itinerary_id,
            'trip_id': trip_id,
            'day_number': request.day_number,
            'message': f'Itinerary saved for day {request.day_number}'
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save itinerary: {str(e)}")


@router.get("/trip/{trip_id}/bookings")
async def get_trip_bookings(
    trip_id: int,
    trip_repo: TripRepository = Depends(get_trip_repository)
):
    """Get all bookings (flights and hotels) for a trip."""
    try:
        trip = await trip_repo.get_trip(trip_id)
        
        if not trip:
            raise HTTPException(status_code=404, detail="Trip not found")
        
        # Get all bookings
        flights = await trip_repo.get_flight_bookings_by_trip(trip_id)
        hotels = await trip_repo.get_hotel_bookings_by_trip(trip_id)
        
        return JSONResponse({
            'success': True,
            'trip_id': trip_id,
            'bookings': {
                'flights': flights,
                'hotels': hotels
            },
            'summary': {
                'total_flights': len(flights),
                'total_hotels': len(hotels),
                'total_bookings': len(flights) + len(hotels)
            }
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve bookings: {str(e)}")
