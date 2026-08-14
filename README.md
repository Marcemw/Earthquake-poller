# Resilient Earthquake Poller + Dashboard API

A resilient Python background polling service and FastAPI web application that consumes earthquake data from the public USGS feed, stores it idempotently in SQLite, and exposes top events via a JSON endpoint.

---

## 🛠️ Requirements & How to Run

### Prerequisites
* Python 3.10+ installed.

### Setup Instructions

1. **Clone the repository and enter the project folder:**
   ```bash
   git clone <https://github.com/Marcemw/Earthquake-poller>
   cd EarthquakePoller
Create and activate a virtual environment:

Bash
python -m venv venv
# On Linux/macOS:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
Install dependencies:

Bash
pip install -r requirements.txt
Run the application:

Bash
uvicorn app.main:app --reload
Access the endpoints:

Health Check: http://127.0.0.1:8000/

Top Earthquakes: http://127.0.0.1:8000/earthquakes/top?limit=10

Interactive Swagger Documentation: http://127.0.0.1:8000/docs

🔑 Key Architecture & Design Decisions
FastAPI + Uvicorn: Chosen for minimal overhead, asynchronous performance, auto-generated OpenAPI documentation, and built-in request parameter validation.

SQLite + Idempotency: Selected SQLite to keep the service zero-config and self-contained. Used the USGS natural key id as PRIMARY KEY combined with ON CONFLICT DO UPDATE (upsert) to guarantee idempotency (polling the same data multiple times will never duplicate rows).

Upstream Resilience:

Network Timeouts: Pings to USGS enforce an explicit 10-second timeout to prevent thread hanging.

Exception Granularity: Explicitly captures Timeout, HTTPError (4xx/5xx), and JSONDecodeError (malformed payload).

Defensive Parsing: Validates dictionary and list structures before extracting data.

Self-Healing: An unhandled error in one polling cycle logs the failure cleanly without crashing the long-lived process, ensuring recovery on the next cycle.

Non-Blocking Background Execution: Uses asyncio.to_thread to run the blocking HTTP polling logic in a separate thread pool, keeping the FastAPI HTTP server responsive at all times.

🚫 What Was Deliberately Left Out (Scope Boundary)
To respect the 3-hour timebox and avoid over-engineering as requested:

No Authentication/Users: Public access only.

No Complex ORM: Used standard sqlite3 driver with parameterized queries to keep dependencies low and performance high.

No External Message Brokers: Used internal asyncio background loops instead of Redis/Celery.

No Heavy Frontend: Exposed clean JSON endpoints instead of an overly complex single-page application.

🤖 AI Assistance & Override Disclosure
In accordance with the prompt guidelines, AI assistance (Gemini) was utilized during the development of this project:

Where AI was used:

Initial scaffolding and project structure design.

Generating systemd service templates.

Drafts for database schema and SQLite ON CONFLICT SQL queries.

Where AI was overridden / corrected / refined:

Concurrency Control: Refined the background task loop to wrap synchronous requests calls inside asyncio.to_thread, preventing thread blocking in FastAPI's main event loop.

Database Column Mapping: Adjusted SQLite row_factory configurations and query parameter mapping (:id, :place) to ensure complete safety against SQL injection and clean Python dict serialization.

Resilience Logic: Deepened exception handling to explicitly distinguish HTTP response statuses from JSON syntax corruption.

🐧 Production VPS Deployment (systemd)
To run this application as a persistent background daemon on Linux:

Copy earthquake-poller.service to /etc/systemd/system/.

Enable and start the service:

Bash
sudo systemctl daemon-reload
sudo systemctl enable earthquake-poller.service
sudo systemctl start earthquake-poller.service
Check service health and logs:

Bash
sudo systemctl status earthquake-poller.service
sudo journalctl -u earthquake-poller.service -f