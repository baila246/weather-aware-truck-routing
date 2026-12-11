# Weather-Aware Truck Routing

A full-stack application that helps truck drivers compare routes based on weather conditions, vehicle load weight, travel time, and safety risks.

## Features

- Generate up to three route alternatives.
- Display routes and checkpoints on an interactive map.
- Analyze weather conditions along each route.
- Evaluate wind, rain, and snowfall risks.
- Apply load-weight safety rules.
- Recommend the safest route while considering travel time.
- Support configurable checkpoint intervals of 10, 25, and 50 miles.
- Explore hourly weather forecasts over a 48-hour period.

## Technology Stack

**Frontend**
- React
- JavaScript
- Vite

**Backend**
- Python
- Django
- Django REST Framework

**External APIs**
- OpenRouteService — routing and directions.
- Open-Meteo — weather forecasts.
- Pelias — geocoding.

## Project Structure

```text
spotter-truck-routing/
├── backend/
│   ├── config/
│   └── routing/
├── frontend/
├── README.md
└── .gitignore
```

## Requirements

- Python
- Node.js and npm
- OpenRouteService API key

## Backend Setup

```bash
cd backend
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install django djangorestframework django-cors-headers requests python-dotenv
```

Configure your environment variables in a `.env` file. Add your OpenRouteService API key using the variable name expected by your Django settings.

Run migrations and start the backend:

```bash
python manage.py migrate
python manage.py runserver
```

Backend URL: `http://127.0.0.1:8000/`

## Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL: `http://localhost:5173/`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health/` | Backend health check |
| POST | `/api/weather/checkpoint/` | Check weather at a checkpoint |
| POST | `/api/routes/analyze/` | Analyze routes and recommend the safest option |

## Security

- Keep API keys in environment variables.
- Never commit `.env` files.
- Do not expose secret keys in frontend code or GitHub.

## Future Improvements

- Deploy the frontend and backend to production.
- Add more comprehensive automated tests.
- Improve weather API resilience and caching.
- Add additional route and weather analytics.

## Author

Developed as part of the Spotter Full Stack Developer assessment.
