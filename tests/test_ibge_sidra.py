import io
import json
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from src.ingest import ibge_sidra


FIXTURES = Path(__file__).parent / "fixtures"
IPCA_QUERY = {
    "table": 7060,
    "territorial_level": 1,
    "territorial_code": "all",
    "variable": 63,
    "category": 7170,
    "start_period": "202501",
    "end_period": "202503",
}


class SidraTests(unittest.TestCase):
    def setUp(self):
        self.ipca_payload = (FIXTURES / "ibge_sidra_ipca.json").read_bytes()
        self.pam_payload = (FIXTURES / "ibge_sidra_pam.json").read_bytes()

    def test_parse_real_monthly_ipca_fixture(self):
        rows = ibge_sidra.parse_payload(self.ipca_payload, table=7060)

        self.assertEqual([row.date for row in rows], [date(2025, month, 1) for month in (1, 2, 3)])
        self.assertEqual(
            [row.value for row in rows], [Decimal("0.96"), Decimal("0.70"), Decimal("1.17")]
        )
        self.assertEqual({row.series_id for row in rows}, {"ibge_sidra_7060_n1_1_v63_c7170"})
        self.assertEqual({(row.unit, row.status) for row in rows}, {("%", "observed")})

    def test_parse_real_annual_pam_fixture(self):
        rows = ibge_sidra.parse_payload(self.pam_payload.decode(), table=5457)

        self.assertEqual([row.date for row in rows], [date(year, 1, 1) for year in (2022, 2023, 2024)])
        self.assertEqual(rows[0].value, Decimal("13454457"))
        self.assertEqual(rows[0].unit, "Toneladas")
        self.assertEqual(rows[0].series_id, "ibge_sidra_5457_n3_41_v214_c40124")

    def test_dimensions_distinguish_series_with_the_same_date(self):
        header, row, *_ = json.loads(self.pam_payload)
        variants = [row, dict(row, D1C="42"), dict(row, D2C="112"), dict(row, D4C="40100")]

        rows = ibge_sidra.parse_payload(json.dumps([header, *variants]), table=5457)

        self.assertEqual(len({item.date for item in rows}), 1)
        self.assertEqual(len({item.series_id for item in rows}), len(variants))

    def test_marker_statuses_preserve_zero_and_missing_values(self):
        header, row, *_ = json.loads(self.ipca_payload)
        markers = ("-", "X", "..", "...", "0.00")
        payload = json.dumps([header, *(dict(row, V=marker) for marker in markers)])

        rows = ibge_sidra.parse_payload(payload, table=7060)

        self.assertEqual(
            [(item.value, item.status) for item in rows],
            [
                (Decimal(0), "zero"),
                (None, "confidential"),
                (None, "not_applicable"),
                (None, "unavailable"),
                (Decimal("0.00"), "observed"),
            ],
        )

    def test_parse_header_without_observations(self):
        header = json.loads(self.ipca_payload)[0]
        self.assertEqual(ibge_sidra.parse_payload(json.dumps([header]), table=7060), [])

    def test_reject_bad_json_shape_and_header(self):
        header, row, *_ = json.loads(self.ipca_payload)
        cases = (
            "{", "{}", "[]", "[{}]", json.dumps([header, None]),
            json.dumps([header, dict(row, D4C=None)]),
        )
        for payload in cases:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                ibge_sidra.parse_payload(payload, table=7060)

        with self.assertRaisesRegex(ValueError, "Cabeçalho SIDRA inesperado"):
            ibge_sidra.parse_payload(self.ipca_payload, table=5457)

    def test_reject_invalid_month_and_number(self):
        header, row, *_ = json.loads(self.ipca_payload)
        cases = (("D3C", "202513"), ("V", "1,23"), ("V", "NaN"), ("V", "Infinity"), ("V", None))
        for key, raw in cases:
            payload = json.dumps([header, dict(row, **{key: raw})])
            with self.subTest(key=key, raw=raw), self.assertRaisesRegex(ValueError, "Linha SIDRA 1"):
                ibge_sidra.parse_payload(payload, table=7060)

    @patch.object(ibge_sidra, "urlopen")
    def test_fetch_uses_official_query_and_returns_original_bytes(self, urlopen):
        urlopen.return_value = io.BytesIO(self.ipca_payload)

        self.assertEqual(ibge_sidra.fetch_payload(**IPCA_QUERY, timeout=6), self.ipca_payload)

        urlopen.assert_called_once()
        request = urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://apisidra.ibge.gov.br/values/t/7060/n1/all/v/63/p/202501-202503/c315/7170",
        )
        self.assertEqual(request.get_header("Accept"), "application/json")
        self.assertEqual(urlopen.call_args.kwargs, {"timeout": 6})

    @patch.object(ibge_sidra, "urlopen")
    def test_fetch_single_pam_period_uses_its_classification(self, urlopen):
        urlopen.return_value = io.BytesIO(self.pam_payload)

        ibge_sidra.fetch_payload(
            table=5457, territorial_level=3, territorial_code=41,
            variable=214, category=40124, start_period="2022",
        )

        request = urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://apisidra.ibge.gov.br/values/t/5457/n3/41/v/214/p/2022/c782/40124",
        )

    @patch.object(ibge_sidra, "urlopen")
    def test_fetch_rejects_invalid_queries_before_request(self, urlopen):
        cases = (
            {"table": 9999}, {"territorial_code": "all/v/99"}, {"category": -1},
            {"start_period": "2025/01"}, {"start_period": "202504"}, {"timeout": float("inf")},
        )
        for overrides in cases:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                ibge_sidra.fetch_payload(**(IPCA_QUERY | overrides))
        urlopen.assert_not_called()
