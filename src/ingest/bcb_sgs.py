"""Client for the Brazilian Central Bank's public time series API."""

import json
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from math import inf
from urllib.parse import urlencode
from urllib.request import urlopen

_BASE_URL = "https://api.bcb.gov.br/dados/serie"


@dataclass(frozen=True, slots=True)
class Observation:
    series_code: int
    date: date
    value: Decimal


def _check_series_code(series_code: int) -> None:
    if type(series_code) is not int or series_code <= 0:
        raise ValueError("SGS series code must be a positive integer")


def build_url(series_code: int, start: date, end: date) -> str:
    """Build an SGS request with inclusive date bounds."""
    _check_series_code(series_code)
    if start > end:
        raise ValueError("SGS end date precedes start date")
    query = urlencode(
        {
            "formato": "json",
            "dataInicial": start.strftime("%d/%m/%Y"),
            "dataFinal": end.strftime("%d/%m/%Y"),
        }
    )
    return f"{_BASE_URL}/bcdata.sgs.{series_code}/dados?{query}"


def fetch_payload(
    series_code: int, start: date, end: date, *, timeout: float = 15.0
) -> bytes:
    """Return the original JSON bytes for archiving or parsing."""
    if not 0 < timeout < inf:
        raise ValueError("SGS timeout must be positive and finite")
    with urlopen(build_url(series_code, start, end), timeout=timeout) as response:
        return response.read()


def parse_payload(payload: bytes | str, series_code: int) -> list[Observation]:
    """Parse SGS observations without I/O or loss of decimal precision."""
    _check_series_code(series_code)
    records = json.loads(payload)
    if not isinstance(records, list):
        raise ValueError("Expected an SGS JSON array of observations")

    observations = []
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise ValueError(f"SGS row {index} must be an object")
        try:
            raw_date = record["data"]
            raw_value = record["valor"]
            if not isinstance(raw_date, str) or not isinstance(raw_value, str):
                raise ValueError("data and valor must be strings")
            observation_date = datetime.strptime(raw_date, "%d/%m/%Y").date()
            value = Decimal(raw_value)
            if not value.is_finite():
                raise ValueError("valor must be finite")
        except (KeyError, InvalidOperation, ValueError) as error:
            message = f"SGS row {index}: {error}"
            raise ValueError(message) from error
        observations.append(Observation(series_code, observation_date, value))
    return observations
