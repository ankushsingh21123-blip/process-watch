import json
from django.test import TestCase, Client
from . import detect

class DetectTests(TestCase):
    def test_rolling_mean(self):
        self.assertEqual(detect.rolling_mean([1, 2, 3, 4], 2), [1.5, 2.5, 3.5])
        self.assertEqual(detect.rolling_mean([1, 2], 5), [])

    def test_zscores_constant(self):
        self.assertEqual(detect.zscores([3, 3, 3]), [0.0, 0.0, 0.0])

    def test_detect_anomalies(self):
        xs = [0.4]*20 + [5.0]
        flags = detect.detect_anomalies(xs, threshold=2.5)
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["index"], 20)

    def test_no_anomalies_in_clean_series(self):
        self.assertEqual(detect.detect_anomalies([1.0, 1.1, 0.9, 1.05, 0.95]), [])

    def test_trend_forecast_linear(self):
        r = detect.trend_forecast([2, 4, 6, 8], steps=2)
        self.assertAlmostEqual(r["slope"], 2.0)
        self.assertEqual(r["r_squared"], 1.0)
        self.assertEqual(r["forecast"], [10.0, 12.0])

    def test_forecast_insufficient(self):
        self.assertIsNone(detect.trend_forecast([1.0]))
        self.assertIsNone(detect.trend_forecast([1, 2], steps=0))

    def test_health_score_perfect(self):
        self.assertEqual(detect.health_score([1.0]*10), 100.0)

    def test_health_score_penalizes_spike(self):
        clean = detect.health_score([1.0]*20)
        spiked = detect.health_score([1.0]*19 + [9.0])
        self.assertLess(spiked, clean)

    def test_health_score_needs_data(self):
        self.assertIsNone(detect.health_score([1.0]))

class ApiTests(TestCase):

    def test_validate_readings_before_saving(self):
        for values in ["123", [True], ["NaN"], ["Infinity"], [10**400]]:
            r = self.client.post("/api/machines", {"readings": values}, content_type="application/json")
            self.assertEqual(r.status_code, 400)

    def test_invalid_append_preserves_history(self):
        created = self.client.post("/api/machines", {"readings": [1, 2]}, content_type="application/json")
        path = "/api/machines/" + str(created.json()["id"])
        for value in [False, "NaN", "Infinity", 10**400]:
            r = self.client.post(path + "/readings", {"value": value}, content_type="application/json")
            self.assertEqual(r.status_code, 400)
        self.assertEqual(self.client.get(path).json()["readings"], [1, 2])
        self.assertEqual(self.client.get(path + "/analyze?threshold=nan").status_code, 400)

    def setUp(self):
        self.c = Client()

    def _create(self, **kw):
        payload = {"name": "C-12", "sensor": "vibration", "readings": [0.4, 0.5, 0.45, 0.6]}
        payload.update(kw)
        r = self.c.post("/api/machines", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(r.status_code, 201)
        return r.json()["id"]

    def test_health(self):
        self.assertEqual(self.c.get("/api/health").json()["status"], "ok")

    def test_create_and_list(self):
        pk = self._create()
        self.assertTrue(any(m["id"] == pk for m in self.c.get("/api/machines").json()["machines"]))

    def test_create_sample(self):
        r = self.c.post("/api/machines", data=json.dumps({"sample": True}), content_type="application/json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["n_readings"], 16)

    def test_bad_readings_rejected(self):
        r = self.c.post("/api/machines", data=json.dumps({"readings": ["x"]}), content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_add_reading_and_flag(self):
        pk = self._create(readings=[1.0] * 20)
        r = self.c.post(f"/api/machines/{pk}/readings", data=json.dumps({"value": 1.0}), content_type="application/json")
        self.assertFalse(r.json()["anomalous_now"])
        r = self.c.post(f"/api/machines/{pk}/readings", data=json.dumps({"value": 9.0}), content_type="application/json")
        self.assertTrue(r.json()["anomalous_now"])

    def test_add_reading_bad(self):
        pk = self._create()
        r = self.c.post(f"/api/machines/{pk}/readings", data=json.dumps({"value": "zz"}), content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_analyze(self):
        pk = self._create()
        r = self.c.get(f"/api/machines/{pk}/analyze").json()
        self.assertIn("health_score", r)
        self.assertIn("rolling_mean_5", r)
        self.assertEqual(self.c.get(f"/api/machines/{pk}/analyze?threshold=zz").status_code, 400)

    def test_forecast(self):
        pk = self._create()
        r = self.c.get(f"/api/machines/{pk}/forecast?steps=3").json()
        self.assertEqual(len(r["forecast"]), 3)
        self.assertEqual(self.c.get(f"/api/machines/{pk}/forecast?steps=zz").status_code, 400)

    def test_404s(self):
        self.assertEqual(self.c.get("/api/machines/999").status_code, 404)
        self.assertEqual(self.c.get("/api/machines/999/analyze").status_code, 404)

    def test_dashboard_renders(self):
        self.assertEqual(self.c.get("/").status_code, 200)
