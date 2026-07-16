import unittest
from emergencies.services.cognitive_processor import process_post

class CognitiveProcessorTests(unittest.TestCase):
    def test_process_post_extracts_info(self):
        text = "Emergency: Fire reported at 123 Main St, Springfield. High urgency!"
        expected = {
            "category": "Fire",
            "address": "123 Main St, Springfield",
            "urgency": "High",
            "confidence": 0.95,
            "summary": "Fire reported at 123 Main St, Springfield"
        }
        result = process_post(text)
        self.assertEqual(result["category"], expected["category"])
        self.assertEqual(result["address"], expected["address"])
        self.assertEqual(result["urgency"], expected["urgency"])
        self.assertIn("summary", result)
        self.assertIn("confidence", result)
