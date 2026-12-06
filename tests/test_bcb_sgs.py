import unittest
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from src.ingest import bcb_sgs

FIXTURES = Path(__file__).with_name("fixtures")


class BcbSgsTests(unittest.TestCase):
    def test_parse_ptax(self):
        rows = bcb_sgs.parse_payload((FIXTURES / "bcb_sgs_ptax.json").read_bytes(), 1)

        self.assertEqual(
            rows,
            [
                bcb_sgs.Observation(1, date(2025, 3, 5), Decimal("5.7914")),
                bcb_sgs.Observation(1, date(2025, 3, 6), Decimal("5.7489")),
                bcb_sgs.Observation(1, date(2025, 3, 7), Decimal("5.7688")),
            ],
        )

    def test_parse_monthly_ipca(self):
        rows = bcb_sgs.parse_payload((FIXTURES / "bcb_sgs_ipca.json").read_text("utf-8"), 433)

        self.assertEqual(
            rows,
            [
                bcb_sgs.Observation(433, date(2025, 1, 1), Decimal("0.16")),
                bcb_sgs.Observation(433, date(2025, 2, 1), Decimal("1.31")),
                bcb_sgs.Observation(433, date(2025, 3, 1), Decimal("0.56")),
            ],
        )

    def test_accepts_empty_response(self):
        self.assertEqual(bcb_sgs.parse_payload("[]", 1), [])

    def test_preserves_negative_and_zero_values(self):
        payload = (
            '[{"data":"01/01/2025","valor":"-0.23"},'
            '{"data":"01/02/2025","valor":"0.00"}]'
        )
        self.assertEqual(
            [row.value for row in bcb_sgs.parse_payload(payload, 433)],
            [Decimal("-0.23"), Decimal("0.00")],
        )

    def test_rejects_invalid_data(self):
        invalid_payloads = [
            '{"erro":"consulta inválida"}',
            '[{"data":"31/02/2025","valor":"1.00"}]',
            '[{"data":"01/01/2025","valor":"NaN"}]',
            '[{"data":"01/01/2025","valor":1.00}]',
            '[{"data":"01/01/2025"}]',
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                bcb_sgs.parse_payload(payload, 1)

    def test_rejects_invalid_query(self):
        start = date(2025, 1, 1)
        end = date(2025, 3, 1)
        with self.assertRaises(ValueError):
            bcb_sgs.build_url(0, start, end)
        with self.assertRaises(ValueError):
            bcb_sgs.build_url(1, end, start)

    @patch("src.ingest.bcb_sgs.urlopen")
    def test_fetch_preserves_raw_bytes(self, open_url):
        fixture = (FIXTURES / "bcb_sgs_ptax.json").read_bytes()
        open_url.return_value = BytesIO(fixture)

        result = bcb_sgs.fetch_payload(1, date(2025, 3, 5), date(2025, 3, 7), timeout=3)

        self.assertEqual(result, fixture)
        open_url.assert_called_once_with(
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados"
            "?formato=json&dataInicial=05%2F03%2F2025&dataFinal=07%2F03%2F2025",
            timeout=3,
        )
