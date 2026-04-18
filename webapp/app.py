from flask import Flask, render_template, request, jsonify
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from semantic_cleaner.text_processor import TextProcessor
from standardizer.schema_validator import SchemaValidator
from standardizer.quality_checker import QualityChecker

app = Flask(__name__)

text_processor = TextProcessor()
schema_validator = SchemaValidator()
quality_checker = QualityChecker()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/load_test_file')
def load_test_file():
    filename = request.args.get('filename', '')

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    test_file = os.path.join(base_dir, 'data', 'test', filename)

    if not os.path.exists(test_file):
        test_file = os.path.join(base_dir, 'data', 'input', filename)

    try:
        with open(test_file, 'r', encoding='utf-8') as f:
            content = f.read()
        return jsonify({'success': True, 'content': content})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/process', methods=['POST'])
def process():
    try:
        data = request.get_json()
        text = data.get('text', '')

        if not text:
            return jsonify({'success': False, 'error': '文本内容为空'})

        cleaned_text = text_processor.clean_text(text)
        reorganized_text = text_processor.reorganize_paragraphs(cleaned_text)

        data_dict = {
            'instruction': 'Process the following text',
            'input': '',
            'output': reorganized_text
        }

        validated_data = schema_validator.convert_to_format(data_dict, 'alpaca')

        pii_result = quality_checker.detect_pii(reorganized_text)
        toxicity_score = quality_checker.check_toxicity(reorganized_text)

        quality_info = {
            'toxicity_score': toxicity_score,
            'text_length': len(reorganized_text),
            'cleaned': toxicity_score == 0 and not pii_result
        }

        return jsonify({
            'success': True,
            'result': validated_data,
            'pii_detected': pii_result,
            'quality_info': quality_info
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/process_file', methods=['POST'])
def process_file():
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '请选择文件'})

        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': '文件名不能为空'})

        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            temp_file.write(file.read())
            temp_file_path = temp_file.name

        # 读取文件内容
        try:
            if file.filename.endswith('.txt'):
                with open(temp_file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
            else:
                # 对于其他格式，暂时只读取文件名
                text = f"文件：{file.filename}\n文件类型：{file.content_type}"
        finally:
            # 清理临时文件
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)

        # 处理文本
        cleaned_text = text_processor.clean_text(text)
        reorganized_text = text_processor.reorganize_paragraphs(cleaned_text)

        data_dict = {
            'instruction': f'Process file: {file.filename}',
            'input': '',
            'output': reorganized_text
        }

        validated_data = schema_validator.convert_to_format(data_dict, 'alpaca')

        pii_result = quality_checker.detect_pii(reorganized_text)
        toxicity_score = quality_checker.check_toxicity(reorganized_text)

        quality_info = {
            'toxicity_score': toxicity_score,
            'text_length': len(reorganized_text),
            'cleaned': toxicity_score == 0 and not pii_result,
            'file_name': file.filename,
            'file_size': len(file.read()) if hasattr(file, 'read') else 0
        }

        return jsonify({
            'success': True,
            'result': validated_data,
            'pii_detected': pii_result,
            'quality_info': quality_info
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)