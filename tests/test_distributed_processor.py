import unittest
import os
import tempfile
from distributed_processor.ray_processor import RayProcessor

class TestDistributedProcessor(unittest.TestCase):
    def setUp(self):
        self.ray_processor = RayProcessor(num_workers=2)
    
    def test_process_batch(self):
        test_items = [{'text': 'Test 1'}, {'text': 'Test 2'}, {'text': 'Test 3'}]
        
        def test_pipeline(item):
            item['processed'] = True
            return item
        
        results = self.ray_processor.process_batch(test_items, test_pipeline)
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertTrue(result['processed'])
    
    def test_process_directory(self):
        with tempfile.TemporaryDirectory() as input_dir, tempfile.TemporaryDirectory() as output_dir:
            test_file = os.path.join(input_dir, 'test.txt')
            with open(test_file, 'w', encoding='utf-8') as f:
                f.write('Test content')
            
            def test_pipeline(text):
                return text.upper()
            
            self.ray_processor.process_directory(input_dir, output_dir, test_pipeline)
            output_file = os.path.join(output_dir, 'test.txt')
            self.assertTrue(os.path.exists(output_file))
    
    def tearDown(self):
        self.ray_processor.shutdown()

if __name__ == '__main__':
    unittest.main()