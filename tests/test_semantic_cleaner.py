import unittest
from semantic_cleaner.text_processor import TextProcessor

class TestSemanticCleaner(unittest.TestCase):
    def setUp(self):
        self.text_processor = TextProcessor()
    
    def test_clean_text(self):
        test_text = "   Hello   World   \n\n   Test   "
        cleaned = self.text_processor.clean_text(test_text)
        self.assertEqual(cleaned, "Hello World\nTest")
    
    def test_reorganize_paragraphs(self):
        test_text = "这是第一句话。这是第二句话。这是第三句话。这是第四句话。"
        reorganized = self.text_processor.reorganize_paragraphs(test_text)
        self.assertIn('。', reorganized)
    
    def test_identify_code_blocks(self):
        test_text = "```python\nprint('Hello')\n```"
        code_blocks = self.text_processor.identify_code_blocks(test_text)
        self.assertEqual(len(code_blocks), 1)
    
    def test_restore_tables(self):
        test_text = "| Name | Age |\n|------|-----|\n| John | 30 |"
        tables = self.text_processor.restore_tables(test_text)
        self.assertEqual(len(tables), 1)

if __name__ == '__main__':
    unittest.main()