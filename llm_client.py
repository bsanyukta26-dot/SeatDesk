
import os

from dotenv import load_dotenv

from mock_llm import mock_parse_trip_request, mock_embed
from schemas import TripQuery


load_dotenv()

LLM_MODE = os.getenv("LLM_MODE", "mock").strip().lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()

GEMINI_EMBEDDING_MODEL = "gemini-embedding-001"


class LLMResponseError(Exception):
    """Raised when the LLM returns an empty or invalid response."""


def _get_gemini_client():
    """Create a Gemini client only when Gemini mode is selected."""

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is missing from the environment"
        )

    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError(
            "Gemini mode requires the google-genai package "
            "and a compatible Python version"
        ) from exc

    return genai.Client(api_key=GEMINI_API_KEY)


def _gemini_parse_trip_request(text: str) -> str:
    """Generate structured trip filters using Gemini."""

    try:
        from google.genai import types
    except ImportError as exc:
        raise RuntimeError(
            "Gemini mode requires google-genai and a compatible Python version"
        ) from exc
    client = _get_gemini_client()

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=text,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=TripQuery,
                system_instruction=(
                    "Extract the user's bus trip search filters. "
                    "Return origin, destination, max_fare_inr and "
                    "bus_type. Use null for any filter not specified. "
                    "Do not invent cities or filter values."
                )
            )
        )

        return response.text or ""

    except Exception as exc:
        raise LLMResponseError(
            "The Gemini request failed"
        ) from exc


def extract_trip_query(text: str) -> TripQuery:
    """Convert a natural-language request into validated trip filters."""

    if LLM_MODE == "mock":
        response = mock_parse_trip_request(text)

    elif LLM_MODE == "gemini":
        response = _gemini_parse_trip_request(text)

    else:
        raise ValueError(
            "Unsupported LLM_MODE. Use 'mock' or 'gemini'."
        )

    if not response or not response.strip():
        raise LLMResponseError(
            "The LLM returned an empty response"
        )

    try:
        return TripQuery.model_validate_json(response)

    except Exception as exc:
        raise LLMResponseError(
            "The LLM returned an invalid response"
        ) from exc


def embed_text(text: str):
    """Create text embeddings using mock or Gemini mode."""

    if LLM_MODE == "mock":
        return mock_embed(text)

    if LLM_MODE == "gemini":
        client = _get_gemini_client()

        try:
            response = client.models.embed_content(
                model=GEMINI_EMBEDDING_MODEL,
                contents=text
            )

            return response.embeddings[0].values

        except Exception as exc:
            raise LLMResponseError(
                "The Gemini embedding request failed"
            ) from exc

    raise ValueError(
        "Unsupported LLM_MODE. Use 'mock' or 'gemini'."
    )
