from format_parser.ocr_processor import OCRProcessor
from format_parser.pdf_processor import PDFProcessor
from semantic_cleaner.text_processor import TextProcessor
from standardizer.schema_validator import SchemaValidator
from standardizer.quality_checker import QualityChecker
from distributed_processor.ray_processor import RayProcessor
import os
import json

class DataFormatGovernancePipeline:
    def __init__(self):
        self.ocr_processor = OCRProcessor()
        self.pdf_processor = PDFProcessor()
        self.text_processor = TextProcessor()
        self.schema_validator = SchemaValidator()
        self.quality_checker = QualityChecker()
        self.ray_processor = RayProcessor()
    
    def process_file(self, file_path):
        ext = os.path.splitext(file_path)[1].lower()
        
        if ext in ['.pdf']:
            text = self.pdf_processor.process_pdf(file_path)
        elif ext in ['.jpg', '.jpeg', '.png']:
            text = self.ocr_processor.process_image(file_path)
        else:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
        
        cleaned_text = self.text_processor.clean_text(text)
        reorganized_text = self.text_processor.reorganize_paragraphs(cleaned_text)
        
        data = {
            'instruction': 'Process the following text',
            'input': '',
            'output': reorganized_text
        }
        
        validated_data = self.schema_validator.convert_to_format(data, 'alpaca')
        quality_check = self.quality_checker.detect_pii(reorganized_text)
        
        if quality_check:
            print(f"PII detected: {quality_check}")
        
        return validated_data
    
    def process_directory(self, input_dir, output_dir):
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
        
        for file in files:
            input_path = os.path.join(input_dir, file)
            output_path = os.path.join(output_dir, f"{os.path.splitext(file)[0]}.json")
            
            try:
                result = self.process_file(input_path)
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                print(f"Processed: {file}")
            except Exception as e:
                print(f"Error processing {file}: {str(e)}")
    
    def distributed_process(self, input_dir, output_dir):
        self.ray_processor.process_directory(input_dir, output_dir)
        self.ray_processor.shutdown()
    
    def run(self, input_path, output_path):
        if os.path.isdir(input_path):
            if os.path.isdir(output_path):
                self.distributed_process(input_path, output_path)
            else:
                print("Output path must be a directory when input is a directory")
        else:
            if os.path.isdir(output_path):
                file_name = os.path.basename(input_path)
                output_file = os.path.join(output_path, f"{os.path.splitext(file_name)[0]}.json")
                result = self.process_file(input_path)
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
            else:
                result = self.process_file(input_path)
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    pipeline = DataFormatGovernancePipeline()
    pipeline.run('data/input', 'data/output')