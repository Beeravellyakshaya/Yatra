# Yatra – Indian Travel Assistant Chatbot

Yatra is a FastAPI-based travel chatbot that helps users plan trips across 40+ Indian cities with route comparisons, travel itineraries, solo travel guides, budget recommendations, and live weather.

## Features
- **Route Planning:** Calculates inter-city distance using the **Haversine formula** and compares flight, train, bus, and car options with estimated fares and travel times.
- **Live Weather:** Fetches real-time city weather using the `wttr.in` API.
- **City Guides:** Provides multi-day itineraries, solo traveller safety tips, and budget-friendly places.
- **OpenAI-Compatible API:** Exposes a `/chat/completions` endpoint validated with **Pydantic**.

## Tech Stack
- **Backend:** Python, FastAPI, Pydantic, Regex, Uvicorn
- **Frontend:** HTML5, CSS3, JavaScript
## How to Run Locally

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/<your-yatra-repo-name>.git
   cd <your-yatra-repo-name>
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Start the server:**
   ```bash
   uvicorn main:app --reload
   ```

4. **Open in your browser:**
   Visit `http://127.0.0.1:8000` (or `http://127.0.0.1:8000/docs` to test the API endpoints).
