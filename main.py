from fastapi import FastAPI, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional, Tuple
import time
import uuid
import datetime
import urllib.request
import urllib.parse
import re
import math

app = FastAPI(title="Yatra – Travel Chatbot")

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def serve_frontend():
    return FileResponse("static/index.html")


# ------------------- Models -------------------
class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    model: str
    messages: List[Message]
    stream: Optional[bool] = False

class ChoiceMessage(BaseModel):
    role: str
    content: str

class Choice(BaseModel):
    index: int
    message: ChoiceMessage
    finish_reason: str

class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

class ChatResponse(BaseModel):
    id: str
    object: str
    created: int
    model: str
    choices: List[Choice]
    usage: Usage


# ------------------- City Coordinates (40+ cities) -------------------
CITY_COORDS = {
    "delhi": (28.6139, 77.2090), "new delhi": (28.6139, 77.2090),
    "mumbai": (19.0760, 72.8777), "bangalore": (12.9716, 77.5946), "bengaluru": (12.9716, 77.5946),
    "chennai": (13.0827, 80.2707), "kolkata": (22.5726, 88.3639), "hyderabad": (17.3850, 78.4867),
    "pune": (18.5204, 73.8567), "ahmedabad": (23.0225, 72.5714), "jaipur": (26.9124, 75.7873),
    "goa": (15.2993, 74.1240), "panaji": (15.4909, 73.8278), "kochi": (9.9312, 76.2673),
    "cochin": (9.9312, 76.2673), "lucknow": (26.8467, 80.9462), "chandigarh": (30.7333, 76.7794),
    "varanasi": (25.3176, 82.9739), "rishikesh": (30.0869, 78.2676), "manali": (32.2432, 77.1892),
    "shimla": (31.1048, 77.1734), "udaipur": (24.5854, 73.7125), "agra": (27.1767, 78.0081),
    "amritsar": (31.6340, 74.8723), "indore": (22.7196, 75.8577), "bhopal": (23.2599, 77.4126),
    "patna": (25.5941, 85.1376), "guwahati": (26.1445, 91.7362), "trivandrum": (8.5241, 76.9366),
    "thiruvananthapuram": (8.5241, 76.9366), "mysore": (12.2958, 76.6394), "mysuru": (12.2958, 76.6394),
    "ooty": (11.4102, 76.6950), "darjeeling": (27.0360, 88.2627), "gangtok": (27.3389, 88.6065),
    "leh": (34.1526, 77.5771), "srinagar": (34.0837, 74.7973), "pondicherry": (11.9416, 79.8083),
    "puducherry": (11.9416, 79.8083), "hampi": (15.3350, 76.4600), "jaisalmer": (26.9157, 70.9083),
    "jodhpur": (26.2389, 73.0243), "pushkar": (26.4897, 74.5511), "rameswaram": (9.2876, 79.3129),
    "kodaikanal": (10.2381, 77.4892), "munnar": (10.0889, 77.0595), "alleppey": (9.4981, 76.3388),
    "alappuzha": (9.4981, 76.3388), "andaman": (11.7401, 92.6586), "port blair": (11.6234, 92.7265)
}


# ------------------- Helper Functions -------------------
def get_current_time() -> str:
    return datetime.datetime.now().strftime("%I:%M %p")


def get_weather(city: str) -> str:
    try:
        city_clean = urllib.parse.quote(city.strip())
        url = f"https://wttr.in/{city_clean}?format=%C+%t"
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.read().decode("utf-8").strip()
    except Exception:
        return "Weather data unavailable"


def haversine(lat1, lon1, lat2, lon2) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat/2)**2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon/2)**2)
    return round(2 * R * math.asin(math.sqrt(a)))


def get_distance(city1: str, city2: str) -> Optional[int]:
    c1 = CITY_COORDS.get(city1.lower().strip())
    c2 = CITY_COORDS.get(city2.lower().strip())
    if c1 and c2:
        return haversine(c1[0], c1[1], c2[0], c2[1])
    return None


def extract_cities(text: str) -> Tuple[Optional[str], Optional[str]]:
    text = text.lower().strip()

    found = []
    for city in CITY_COORDS:
        if re.search(rf"\b{re.escape(city)}\b", text):
            found.append(city)

    seen = set()
    unique = []
    for c in found:
        if c not in seen:
            seen.add(c)
            unique.append(c)

    if len(unique) >= 2:
        return unique[0], unique[1]

    patterns = [
        r"(?:from\s+)?([a-z\s]{3,25}?)\s+to\s+([a-z\s]{3,25})",
        r"between\s+([a-z\s]{3,25}?)\s+and\s+([a-z\s]{3,25})",
    ]
    for pat in patterns:
        match = re.search(pat, text)
        if match:
            c1 = re.sub(r"\b(from|please|want|go|travel|the|a)\b", "", match.group(1)).strip()
            c2 = re.sub(r"\b(to|please|want|go|travel|the|a)\b", "", match.group(2)).strip()
            return c1, c2

    return None, None


def generate_travel_options(origin: str, destination: str) -> str:
    dist = get_distance(origin, destination)
    w_origin = get_weather(origin)
    w_dest = get_weather(destination)

    if dist is None:
        return (
            f"Sorry, I don't have exact coordinates for **{origin.title()}** or **{destination.title()}**.\n"
            "Try major cities like Delhi, Mumbai, Bangalore, Goa, Jaipur, Manali, etc."
        )

    if dist < 300:
        flight = "Not practical for this short distance"
        train = "₹400 – ₹1,800"
        bus = "₹350 – ₹1,400"
        car = "₹1,800 – ₹4,000"
    elif dist < 700:
        flight = "₹3,200 – ₹7,500"
        train = "₹900 – ₹2,800"
        bus = "₹700 – ₹2,400"
        car = "₹3,500 – ₹7,500"
    else:
        flight = "₹4,000 – ₹11,000"
        train = "₹1,200 – ₹3,500"
        bus = "₹1,000 – ₹3,000"
        car = "Usually not recommended"

    flight_time = f"~{round(dist/750 + 1.8, 1)} hrs" if dist > 350 else "Not recommended"
    train_time = f"~{round(dist/55, 1)} – {round(dist/45, 1)} hrs"
    bus_time = f"~{round(dist/45, 1)} – {round(dist/38, 1)} hrs"
    car_time = f"~{round(dist/50, 1)} hrs"

    reply = f"""**{origin.title()} → {destination.title()}**

**Distance**: {dist} km

**Live Weather**:
• {origin.title()}: {w_origin}
• {destination.title()}: {w_dest}

### Transport Options

**1. Flight**
• Duration : {flight_time}
• Price    : {flight}
• Check    : IndiGo, Air India, SpiceJet, Akasa

**2. Train (IRCTC)**
• Duration : {train_time}
• Price    : {train}
• Check    : IRCTC website / app

**3. Bus**
• Duration : {bus_time}
• Price    : {bus}
• Check    : redBus, AbhiBus

**4. Car / Taxi**
• Duration : {car_time}
• Price    : {car}
• Check    : Uber Intercity, Savaari

---
**Quick Advice**: """

    if dist < 280:
        reply += "Bus or Car is usually most convenient."
    elif dist < 650:
        reply += "Train offers the best balance of price and comfort."
    else:
        reply += "Flight is the most practical choice."

    reply += "\n\nWould you like a travel plan, solo guide, or budget places for the destination?"
    return reply


def get_city_travel_plan(city: str) -> str:
    city_title = city.title()
    weather = get_weather(city)

    detailed_plans = {
        "delhi": """**1-2 Day Travel Plan – Delhi**
**Day 1**: Red Fort → Jama Masjid → Chandni Chowk → India Gate
**Day 2**: Qutub Minar → Humayun’s Tomb → Lotus Temple → Connaught Place
**Tip**: Use Delhi Metro + Uber.""",
        "mumbai": """**1-2 Day Travel Plan – Mumbai**
**Day 1**: Gateway of India → Colaba → Marine Drive → Chowpatty
**Day 2**: Elephanta Caves → Bandra Fort → Juhu Beach
**Tip**: Local trains are fast but crowded.""",
        "goa": """**2-3 Day Travel Plan – Goa**
**Day 1**: Baga / Calangute / Anjuna (North)
**Day 2**: Palolem / Agonda (South)
**Day 3**: Old Goa churches + Spice Plantation
**Tip**: Rent a scooter.""",
        "jaipur": """**1-2 Day Travel Plan – Jaipur**
**Day 1**: Amber Fort → City Palace → Jantar Mantar → Hawa Mahal
**Day 2**: Nahargarh Fort sunset → Local bazaars
**Tip**: Start early.""",
        "manali": """**2-3 Day Travel Plan – Manali**
**Day 1**: Hadimba Temple → Mall Road → Old Manali
**Day 2**: Solang Valley
**Day 3**: Riverside cafes / Jogini waterfall
**Tip**: Carry warm clothes."""
    }

    if city.lower() in detailed_plans:
        return detailed_plans[city.lower()] + f"\n\n**Current Weather**: {weather}"

    return f"""**Travel Plan for {city_title}**

**Current Weather**: {weather}

**Suggested 1-2 Day Plan**:

**Day 1 – Main Highlights**
- Morning: Main monument / fort / temple
- Afternoon: Local market + street food
- Evening: Viewpoint / lake / beach / park

**Day 2 – Deeper Experience**
- Morning: Museum / palace / nature spot
- Afternoon: Café hopping or local experience
- Evening: Sunset point + dinner

**Pro Tips**:
- Download offline Google Maps
- Prefer Uber/Ola or local buses
- Try the famous local food

Would you also like a **Solo Traveller Guide** or **Budget Places** for {city_title}?"""


def get_solo_guide(city: str) -> str:
    city_title = city.title()
    return f"""**Solo Traveller Guide – {city_title}**

**Safety Tips**
- Stay in well-reviewed hostels or hotels in central areas
- Share live location with family/friends
- Avoid isolated areas after 9-10 PM
- Prefer Uber/Ola at night

**Best Solo Experiences**
- Join walking tours or hostel activities
- Eat at busy local places
- Talk to other travellers
- Keep digital + physical copy of ID

**Money Tip**: UPI + some cash works best.

**Current Weather**: {get_weather(city)}

Would you like budget-friendly places in {city_title} too?"""


def get_budget_places(city: str) -> str:
    city_title = city.title()

    budget_data = {
        "delhi": "India Gate, Lodhi Garden, Jama Masjid, Chandni Chowk, Qutub Minar, street food",
        "mumbai": "Marine Drive, Gateway of India, Chowpatty, Bandra Fort, Juhu Beach, local trains",
        "goa": "Palolem, Agonda, Arambol beaches, Fontainhas, Old Goa churches, local markets",
        "jaipur": "Hawa Mahal (outside), City Palace area, Johari Bazaar, Nahargarh Fort, street food",
        "manali": "Hadimba Temple, Mall Road, Old Manali, riverside walks, Jogini waterfall"
    }

    places = budget_data.get(city.lower(),
             "public parks, free viewpoints, local markets, temples/churches, lakes or beaches, street food areas")

    return f"""**Budget-Friendly Places in {city_title}**

• {places}

**Extra Budget Tips**:
- Eat at local dhabas / thali places
- Use public transport or shared cabs
- Many viewpoints and markets are free

**Current Weather**: {get_weather(city)}

Want a full travel plan for {city_title}?"""


# ------------------- Main Reply Logic -------------------
def generate_reply(messages: List[Message]) -> str:
    last_user = next((m.content.strip() for m in reversed(messages) if m.role == "user"), "")
    last_user_lower = last_user.lower().strip()

    # Greetings
    pure_greetings = ["hello", "hi", "hey", "namaste", "namaskar"]
    if last_user_lower in pure_greetings or any(last_user_lower.startswith(g + " ") for g in pure_greetings):
        return (
            f"Namaste! I am **Yatra**, your travel assistant.\n"
            f"Current time: {get_current_time()}\n\n"
            "You can ask me:\n"
            "• Delhi to Mumbai\n"
            "• Travel plan for Goa\n"
            "• Solo traveller guide for Manali\n"
            "• Budget places in Jaipur"
        )

    if any(q in last_user_lower for q in ["who are you", "what are you", "your name"]):
        return (
            "I am **Yatra** — your friendly travel companion. "
            "I help with routes, city travel plans, solo travel tips and budget places."
        )

    # City-based features
    for city in CITY_COORDS:
        if re.search(rf"\b{re.escape(city)}\b", last_user_lower):
            if any(w in last_user_lower for w in ["plan", "itinerary", "travel plan", "schedule"]):
                return get_city_travel_plan(city)
            if any(w in last_user_lower for w in ["solo", "alone", "single"]):
                return get_solo_guide(city)
            if any(w in last_user_lower for w in ["budget", "cheap", "inexpensive", "affordable", "low cost"]):
                return get_budget_places(city)

            # Only city name
            if last_user_lower.strip() in [city, city + " travel", "visit " + city]:
                return (
                    f"You mentioned **{city.title()}**. What would you like?\n\n"
                    f"1. Travel plan for {city.title()}\n"
                    f"2. Solo traveller guide\n"
                    f"3. Budget-friendly places\n"
                    f"4. Route from another city to {city.title()}"
                )

    # Route (City A to City B)
    origin, destination = extract_cities(last_user)
    if origin and destination:
        return generate_travel_options(origin, destination)

    # Weather
    if "weather" in last_user_lower:
        for city in CITY_COORDS:
            if city in last_user_lower:
                return f"Current weather in **{city.title()}**: {get_weather(city)}"
        return "Please specify the city (example: weather in Goa)."

    if any(w in last_user_lower for w in ["help", "what can you do"]):
        return (
            "I can help you with:\n"
            "• Route options (Flight / Train / Bus / Car)\n"
            "• City Travel Plans\n"
            "• Solo Traveller Guides\n"
            "• Budget-friendly places\n"
            "• Live weather\n\n"
            "Examples:\n"
            "• Delhi to Goa\n"
            "• Travel plan for Manali\n"
            "• Solo guide for Jaipur\n"
            "• Budget places in Mumbai"
        )

    return (
        "I am focused on travel in India.\n\n"
        "Try asking:\n"
        "• Delhi to Mumbai\n"
        "• Travel plan for Goa\n"
        "• Solo traveller guide for Manali\n"
        "• Budget places in Jaipur"
    )


# ------------------- API Endpoint -------------------
@app.post("/chat/completions", response_model=ChatResponse)
async def chat_completions(body: ChatRequest, authorization: Optional[str] = Header(None)):
    reply = generate_reply(body.messages)

    prompt_tokens = sum(len(m.content.split()) for m in body.messages)
    completion_tokens = len(reply.split())

    return ChatResponse(
        id=f"chatcmpl-{uuid.uuid4().hex[:12]}",
        object="chat.completion",
        created=int(time.time()),
        model=body.model or "yatra-travel",
        choices=[
            Choice(
                index=0,
                message=ChoiceMessage(role="assistant", content=reply),
                finish_reason="stop"
            )
        ],
        usage=Usage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens
        )
    )