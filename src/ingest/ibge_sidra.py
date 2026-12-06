"""Fetch and parse the IBGE SIDRA values API for IPCA (7060) and PAM (5457)."""

import json
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from math import inf
from typing import Literal
from urllib.request import Request, urlopen

_BASE_URL = "https://apisidra.ibge.gov.br/values"
_TABLES = {
    7060: ("Mês", 315, "Geral, grupo, subgrupo, item e subitem"),
    5457: ("Ano", 782, "Produto das lavouras temporárias e permanentes"),
}
_CODE = re.compile(r"[0-9]+")
_NUMBER = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")

SidraStatus = Literal["observed", "zero", "confidential", "not_applicable", "unavailable"]
_MARKERS: dict[str, tuple[Decimal | None, SidraStatus]] = {
    "-": (Decimal(0), "zero"),
    "X": (None, "confidential"),
    "..": (None, "not_applicable"),
    "...": (None, "unavailable"),
}


@dataclass(frozen=True, slots=True)
class SidraRow:
    table: int
    territorial_level: str
    territorial_code: str
    variable: str
    category: str
    date: date
    value: Decimal | None
    status: SidraStatus
    unit: str

    @property
    def series_id(self) -> str:
        return (
            f"ibge_sidra_{self.table}_n{self.territorial_level}_{self.territorial_code}"
            f"_v{self.variable}_c{self.category}"
        )


def _table_schema(table: int) -> tuple[str, int, str]:
    if type(table) is not int or table not in _TABLES:
        raise ValueError("A tabela SIDRA deve ser 7060 (IPCA) ou 5457 (PAM)")
    return _TABLES[table]


def _period_date(period: object, period_label: str) -> date:
    width = 6 if period_label == "Mês" else 4
    if not isinstance(period, str) or len(period) != width or not _CODE.fullmatch(period):
        raise ValueError(f"Período SIDRA inválido {period!r}, esperados {width} dígitos")
    try:
        return date(int(period[:4]), int(period[4:] or "1"), 1)
    except ValueError as error:
        raise ValueError(f"Período SIDRA inválido no calendário {period!r}") from error


def fetch_payload(
    *,
    table: int,
    territorial_level: int,
    territorial_code: int | Literal["all"],
    variable: int,
    category: int,
    start_period: str,
    end_period: str | None = None,
    timeout: float = 15.0,
) -> bytes:
    """Fetch an unchanged JSON response for one variable, category and period range."""
    period_label, classification, _ = _table_schema(table)
    codes = (territorial_level, variable, category)
    if territorial_code != "all":
        codes += (territorial_code,)
    if any(type(code) is not int or code < 0 for code in codes):
        raise ValueError("Os códigos da consulta SIDRA devem ser inteiros não negativos")
    if not 0 < timeout < inf:
        raise ValueError("O timeout deve ser positivo e finito")

    start_date = _period_date(start_period, period_label)
    period = start_period
    if end_period is not None:
        if _period_date(end_period, period_label) < start_date:
            raise ValueError("O período final SIDRA precede o inicial")
        period = f"{start_period}-{end_period}"

    url = (
        f"{_BASE_URL}/t/{table}/n{territorial_level}/{territorial_code}/v/{variable}"
        f"/p/{period}/c{classification}/{category}"
    )
    request = Request(url, headers={"Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        return response.read()


def _parse_value(raw: object) -> tuple[Decimal | None, SidraStatus]:
    if isinstance(raw, str):
        if raw in _MARKERS:
            return _MARKERS[raw]
        if _NUMBER.fullmatch(raw):
            return Decimal(raw), "observed"
    raise ValueError(f"Valor SIDRA inválido {raw!r}")


def parse_payload(payload: bytes | str, table: int) -> list[SidraRow]:
    """Parse SIDRA's territory, variable, period, category response without I/O."""
    period_label, _, category_label = _table_schema(table)
    try:
        document = json.loads(payload)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("JSON SIDRA inválido") from error

    if not isinstance(document, list) or not document or not isinstance(document[0], dict):
        raise ValueError("A resposta SIDRA deve conter uma lista com cabeçalho")
    header = document[0]
    if (
        header.get("NC") != "Nível Territorial (Código)"
        or header.get("D2C") != "Variável (Código)"
        or header.get("D3C") != f"{period_label} (Código)"
        or header.get("D4C") != f"{category_label} (Código)"
        or header.get("V") != "Valor"
    ):
        raise ValueError(f"Cabeçalho SIDRA inesperado para a tabela {table}")

    rows = []
    for index, item in enumerate(document[1:], start=1):
        if not isinstance(item, dict):
            raise ValueError(f"A linha SIDRA {index} deve ser um objeto")
        codes = [item.get(key) for key in ("NC", "D1C", "D2C", "D4C")]
        if any(not isinstance(code, str) or not _CODE.fullmatch(code) for code in codes):
            raise ValueError(f"Identidade ausente ou inválida na linha SIDRA {index}")
        territorial_level, territorial_code, variable, category = codes
        unit = item.get("MN")
        if not isinstance(unit, str) or not unit.strip():
            raise ValueError(f"Unidade ausente na linha SIDRA {index}")
        try:
            observation_date = _period_date(item.get("D3C"), period_label)
            value, status = _parse_value(item.get("V"))
        except ValueError as error:
            raise ValueError(f"Linha SIDRA {index}: {error}") from error
        rows.append(
            SidraRow(
                table=table,
                territorial_level=territorial_level,
                territorial_code=territorial_code,
                variable=variable,
                category=category,
                date=observation_date,
                value=value,
                status=status,
                unit=unit,
            )
        )
    return rows
