"""
Feedback Storage Service.

This service handles the storage and retrieval of user feedback on mappings.
For this implementation, feedback is stored in a simple JSON file, acting as a
lightweight database.
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any

from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Define the path for the feedback storage file
STORAGE_PATH = Path("data/feedback_log.json")

class FeedbackEntry(BaseModel):
    feedback_id: str
    timestamp: datetime
    payload: Dict[str, Any]

def _load_feedback_log() -> List[Dict[str, Any]]:
    """Load the feedback log from the JSON file."""
    if not STORAGE_PATH.exists():
        return []
    try:
        with STORAGE_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        logger.error(f"Failed to load feedback log: {e}")
        return []

def _save_feedback_log(log: List[Dict[str, Any]]) -> None:
    """Save the feedback log to the JSON file."""
    try:
        STORAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with STORAGE_PATH.open("w", encoding="utf-8") as f:
            json.dump(log, f, indent=2, default=str)
    except IOError as e:
        logger.error(f"Failed to save feedback log: {e}")

async def record_feedback(feedback_id: str, feedback_payload: Dict[str, Any]) -> None:
    """
    Records a new piece of feedback by appending it to the JSON log file.

    Args:
        feedback_id: The unique ID for this feedback.
        feedback_payload: The data of the feedback to record.
    """
    logger.info(f"Recording feedback {feedback_id}")
    log = _load_feedback_log()

    entry = FeedbackEntry(
        feedback_id=feedback_id,
        timestamp=datetime.now(timezone.utc),
        payload=feedback_payload,
    )

    log.append(entry.dict())
    _save_feedback_log(log)
    logger.info(f"Feedback {feedback_id} successfully recorded to {STORAGE_PATH}")
