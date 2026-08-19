import unittest
from src.pantry_expiry_queue import ValidationError, analyze, markdown, parse
class PantryTests(unittest.TestCase):
 def items(self): return parse({"items":[{"id":"a","name":"А","category":"Х","quantity":1,"unit":"шт","expires_on":"2026-08-18"},{"id":"b","name":"Б","category":"Х","quantity":1,"unit":"шт","expires_on":"2026-08-22"},{"id":"c","name":"В","category":"Х","quantity":1,"unit":"шт","expires_on":"2026-09-01"}]})
 def test_marks_expired_and_soon(self):
  report=analyze(self.items(),"2026-08-20",5); self.assertEqual([x["state"] for x in report["items"]],["expired","use_soon","ok"])
 def test_keeps_exact_horizon(self): self.assertEqual(analyze(self.items(),"2026-08-20",2)["summary"]["use_soon"],1)
 def test_rejects_duplicate_id(self):
  with self.assertRaises(ValidationError): parse({"items":[{"id":"x","name":"А","category":"Х","quantity":1,"unit":"шт","expires_on":"2026-01-01"},{"id":"x","name":"Б","category":"Х","quantity":1,"unit":"шт","expires_on":"2026-01-01"}]})
 def test_rejects_bad_horizon(self):
  with self.assertRaises(ValidationError): analyze([],"2026-08-20",-1)
 def test_markdown_has_table(self): self.assertIn("| Продукт |",markdown(analyze(self.items(),"2026-08-20")))
if __name__=="__main__": unittest.main()
