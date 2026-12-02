
import os

from dotenv import load_dotenv

from mock_llm import mock_parse_trip_request
from schemas import TripQuery


load_dotenv()

LLM_MODE = os.getenv("LLM_MODE", "mock").strip().lower()


class LLMResponseError(Exception):
    """Raised when the LLM returns an empty or invalid response."""


def extract_trip_query(text: str) -> TripQuery:
    """
    Convert a natural-language trip request into validated trip filters.
    """

    if LLM_MODE == "mock":
        response = mock_parse_trip_request(text)
    else:
        raise ValueError(
            "Unsupported LLM_MODE. Currently supported mode: mock"
        )

    if not response or not response.strip():
        raise LLMResponseError("The LLM returned an empty response")

    try:
        return TripQuery.model_validate_json(response)

    except Exception as exc:
        raise LLMResponseError(
            "The LLM returned an invalid response"
        ) from exc
