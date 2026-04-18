import unittest
from standardizer.schema_validator import SchemaValidator
from standardizer.quality_checker import QualityChecker

class TestStandardizer(unittest.TestCase):
    def setUp(self):
        self.schema_validator = SchemaValidator()
        self.quality_checker = QualityChecker()
    
    def test_schema_validation(self):
        valid_data = {
            'instruction': 'Test instruction',
            'input': 'Test input',
            'output': 'Test output'
        }
        result = self.schema_validator.validate(valid_data, 'alpaca')
        self.assertTrue(result)
    
    def test_pii_detection(self):
        test_text = "My email is test@example.com and phone is 13812345678"
        pii = self.quality_checker.detect_pii(test_text)
        self.assertIn('email', pii)
        self.assertIn('phone', pii)
    
    def test_toxicity_check(self):
        test_text = "This is a normal text"
        score = self.quality_checker.check_toxicity(test_text)
        self.assertEqual(score, 0)
    
    def test_length_analysis(self):
        test_texts = ["Short", "Medium length text", "Long text that is longer than the others"]
        analysis = self.quality_checker.analyze_length_distribution(test_texts)
        self.assertIn('mean', analysis)
        self.assertIn('median', analysis)

if __name__ == '__main__':
    unittest.main()