import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import fitz

from app import config
from app.services.decision_service import saw_compare
from app.services.document_service import DocumentService


class DecisionTests(unittest.TestCase):
    def test_saw_prefers_lower_distance_and_price(self):
        rows = [
            {"name": "A", "distance": 4, "price": 9000, "rating": 4.2, "access": 1},
            {"name": "B", "distance": 8, "price": 14000, "rating": 4.8, "access": 1},
        ]
        weights = {"distance": 0.30, "price": 0.25, "rating": 0.30, "access": 0.15}
        directions = {"distance": "min", "price": "min", "rating": "max", "access": "max"}
        result = saw_compare(rows, weights, directions)
        self.assertEqual(len(result), 2)
        self.assertGreater(result[0]["score"], result[1]["score"])

    def test_saw_returns_empty_for_no_rows(self):
        self.assertEqual(saw_compare([], {"price": 1}, {"price": "min"}), [])


class DocumentTests(unittest.TestCase):
    def test_extract_common_lab_values(self):
        service = DocumentService()
        text = "Гемоглобин 125 г/л\nГлюкоза 5.4 ммоль/л\nХолестерин 4.7 ммоль/л"
        found = service.extract_common_values(text)
        self.assertEqual(len(found), 3)
        self.assertEqual(found[0][0], "Гемоглобин")
        self.assertEqual(found[0][1], "125")

    def test_unknown_text_does_not_create_values(self):
        service = DocumentService()
        self.assertEqual(service.extract_common_values("Жалпы қан талдауы"), [])

    def test_read_pdf_and_copy_file(self):
        service = DocumentService()
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            pdf_path = temp_path / "sample.pdf"
            output_dir = temp_path / "saved"
            output_dir.mkdir()

            pdf = fitz.open()
            page = pdf.new_page()
            page.insert_text((72, 72), "Hemoglobin 125 g/L")
            pdf.save(pdf_path)
            pdf.close()

            with patch.object(config, "DOCUMENT_DIR", output_dir):
                result = service.read_file(pdf_path)

            self.assertIn("Hemoglobin", result["text"])
            self.assertTrue(Path(result["path"]).exists())
            self.assertEqual(Path(result["path"]).suffix, ".pdf")


class TwoGisTests(unittest.TestCase):
    def test_linestring_parser_ignores_altitude(self):
        from app.services.dgis_service import TwoGisService
        points = TwoGisService._read_linestring(
            "LINESTRING(71.40 51.12 17000, 71.41 51.13 17100)"
        )
        self.assertEqual(points, [[71.4, 51.12], [71.41, 51.13]])

    def test_walking_route_uses_walking_points_and_returns_geometry(self):
        from app.services.dgis_service import TwoGisService

        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return {
                    "status": "OK",
                    "result": [{
                        "total_distance": 1200,
                        "total_duration": 900,
                        "begin_pedestrian_path": {
                            "geometry": {"selection": "LINESTRING(71.40 51.12, 71.401 51.121)"}
                        },
                        "maneuvers": [{
                            "comment": "Солға бұрылыңыз",
                            "outcoming_path": {
                                "geometry": [{
                                    "selection": "LINESTRING(71.401 51.121 17000, 71.402 51.122 17010)"
                                }]
                            }
                        }],
                        "end_pedestrian_path": {
                            "geometry": {"selection": "LINESTRING(71.402 51.122, 71.403 51.123)"}
                        },
                    }]
                }

        with patch("app.services.dgis_service.config.DGIS_ROUTING_KEY", "test-key"):
            with patch("app.services.dgis_service.requests.post", return_value=FakeResponse()) as request:
                result = TwoGisService().build_pedestrian_route(71.4, 51.12, 71.403, 51.123)

        body = request.call_args.kwargs["json"]
        self.assertEqual(body["transport"], "walking")
        self.assertEqual([p["type"] for p in body["points"]], ["walking", "walking"])
        self.assertEqual(result["distance"], 1200)
        self.assertGreaterEqual(len(result["coordinates"]), 4)
        self.assertIn("Солға бұрылыңыз", result["directions"])


if __name__ == "__main__":
    unittest.main()
