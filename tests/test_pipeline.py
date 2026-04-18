import unittest
import os
import tempfile
from pipeline import DataFormatGovernancePipeline

class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.pipeline = DataFormatGovernancePipeline()
    
    def test_process_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write('Test content for processing')
            test_file = f.name
        
        result = self.pipeline.process_file(test_file)
        self.assertIn('instruction', result)
        self.assertIn('input', result)
        self.assertIn('output', result)
        
        os.unlink(test_file)
    
    def test_process_directory(self):
        with tempfile.TemporaryDirectory() as input_dir, tempfile.TemporaryDirectory() as output_dir:
            test_file = os.path.join(input_dir, 'test.txt')
            with open(test_file, 'w', encoding='utf-8') as f:
                f.write('Test content for directory processing')
            
            self.pipeline.process_directory(input_dir, output_dir)
            output_file = os.path.join(output_dir, 'test.json')
            self.assertTrue(os.path.exists(output_file))

if __name__ == '__main__':
    unittest.main()