import logging
import requests
from typing import List, Dict, Any
from app.database import save_earthquakes

# Configuración básica de logs para auditar la ejecución
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("earthquake_poller")

USGS_FEED_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson"
HTTP_TIMEOUT_SECONDS = 10


def fetch_raw_data() -> Dict[str, Any]:
    """
    Fetches raw GeoJSON data from USGS API with strict timeouts and error handling.
    Returns parsed JSON dictionary or raises an exception if fetching fails.
    """
    response = requests.get(USGS_FEED_URL, timeout=HTTP_TIMEOUT_SECONDS)
    # Raises an HTTPError if the status code is 4xx or 5xx
    response.raise_for_status()
    # .json() will raise json.JSONDecodeError if content isn't valid JSON
    return response.json()


def parse_earthquake_features(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Safely parses features list from GeoJSON payload.
    Defends against missing keys or unexpected data structures.
    """
    parsed_records = []

    if not isinstance(data, dict):
        logger.warning("Payload root is not a JSON object/dict.")
        return parsed_records

    features = data.get("features", [])
    if not isinstance(features, list):
        logger.warning("'features' key is missing or not a list.")
        return parsed_records

    for feature in features:
        # Defensive programming: skip items that aren't dicts or don't have an 'id'
        if not isinstance(feature, dict):
            continue

        event_id = feature.get("id")
        properties = feature.get("properties")

        if not event_id or not isinstance(properties, dict):
            continue

        parsed_records.append({
            "id": str(event_id),
            "place": properties.get("place", "Unknown location"),
            "magnitude": properties.get("mag"),
            "time": properties.get("time"),
            "url": properties.get("url")
        })

    return parsed_records


def poll_earthquakes() -> bool:
    """
    Main job function called on schedule.
    Wraps all external interactions in defensive try/except blocks to ensure zero crashes.
    """
    logger.info("Starting earthquake polling cycle...")

    try:
        raw_data = fetch_raw_data()
        records = parse_earthquake_features(raw_data)

        if records:
            count = save_earthquakes(records)
            logger.info(f"Successfully processed {len(records)} records ({count} updated/inserted).")
        else:
            logger.info("No valid earthquake records found in this cycle.")

        return True

    except requests.exceptions.Timeout:
        logger.error(f"Polling failed: Request to USGS timed out after {HTTP_TIMEOUT_SECONDS}s.")
    except requests.exceptions.HTTPError as err:
        logger.error(f"Polling failed: HTTP Error received from USGS ({err.response.status_code}).")
    except requests.exceptions.RequestException as err:
        logger.error(f"Polling failed: Network or connection error ({err}).")
    except ValueError as err:  # Catches JSONDecodeError
        logger.error(f"Polling failed: Received malformed/non-JSON response ({err}).")
    except Exception as err:
        logger.error(f"Polling failed: Unexpected error during execution: {err}", exc_info=True)

    return False
