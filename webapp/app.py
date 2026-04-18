#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web应用后端模块

基于Flask的Web应用后端，提供以下功能：
1. 主页面渲染
2. 测试文件加载
3. 文本处理
4. 文件上传和处理
"""

from flask import Flask, render_template, request, jsonify
import os
import sys
import tempfile

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入处理器
from semantic_cleaner.text_processor import TextProcessor
from standardizer.schema_validator import SchemaValidator
from standardizer.quality_checker import QualityChecker

# 初始化Flask应用
app = Flask(__name__)

# 初始化处理器实例
text_processor = TextProcessor()  # 文本处理器
schema_validator = SchemaValidator()  # Schema验证器
quality_checker = QualityChecker()  # 质量检测器

@app.route('/')
def index():
    """
    主页面路由
    
    Returns:
        渲染的index.html模板
    """
    return render_template('index.html')

@app.route('/load_test_file')
def load_test_file():
    """
    加载测试文件路由
    
    Returns:
        JSON格式的文件内容或错误信息
    """
    # 获取请求参数中的文件名
    filename = request.args.get('filename', '')

    # 构建文件路径
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    test_file = os.path.join(base_dir, 'data', 'test', filename)

    # 如果测试目录中没有该文件，尝试从输入目录查找
    if not os.path.exists(test_file):
        test_file = os.path.join(base_dir, 'data', 'input', filename)

    try:
        # 读取文件内容
        with open(test_file, 'r', encoding='utf-8') as f:
            content = f.read()
        return jsonify({'success': True, 'content': content})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/process', methods=['POST'])
def process():
    """
    处理文本路由
    
    Returns:
        JSON格式的处理结果或错误信息
    """
    try:
        # 获取JSON数据
        data = request.get_json()
        text = data.get('text', '')

        # 检查文本是否为空
        if not text:
            return jsonify({'success': False, 'error': '文本内容为空'})

        # 处理文本
        cleaned_text = text_processor.clean_text(text)  # 清理文本
        reorganized_text = text_processor.reorganize_paragraphs(cleaned_text)  # 重组段落

        # 构建数据结构
        data_dict = {
            'instruction': 'Process the following text',
            'input': '',
            'output': reorganized_text
        }

        # 格式转换
        validated_data = schema_validator.convert_to_format(data_dict, 'alpaca')

        # 质量检查
        pii_result = quality_checker.detect_pii(reorganized_text)  # 检测PII信息
        toxicity_score = quality_checker.check_toxicity(reorganized_text)  # 检测毒性内容

        # 构建质量信息
        quality_info = {
            'toxicity_score': toxicity_score,  # 毒性得分
            'text_length': len(reorganized_text),  # 文本长度
            'cleaned': toxicity_score == 0 and not pii_result  # 是否干净（无毒性和PII）
        }

        # 返回处理结果
        return jsonify({
            'success': True,
            'result': validated_data,  # 处理后的结果
            'pii_detected': pii_result,  # 检测到的PII信息
            'quality_info': quality_info  # 质量信息
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/process_file', methods=['POST'])
def process_file():
    """
    处理上传文件路由
    
    Returns:
        JSON格式的处理结果或错误信息
    """
    try:
        # 检查是否有文件上传
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '请选择文件'})

        file = request.files['file']
        # 检查文件名是否为空
        if file.filename == '':
            return jsonify({'success': False, 'error': '文件名不能为空'})

        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            temp_file.write(file.read())
            temp_file_path = temp_file.name

        # 读取文件内容
        try:
            if file.filename.endswith('.txt'):
                # 对于文本文件，读取其内容
                with open(temp_file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
            else:
                # 对于其他格式，暂时只读取文件名和类型
                text = f"文件：{file.filename}\n文件类型：{file.content_type}"
        finally:
            # 清理临时文件
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)

        # 处理文本
        cleaned_text = text_processor.clean_text(text)  # 清理文本
        reorganized_text = text_processor.reorganize_paragraphs(cleaned_text)  # 重组段落

        # 构建数据结构
        data_dict = {
            'instruction': f'Process file: {file.filename}',
            'input': '',
            'output': reorganized_text
        }

        # 格式转换
        validated_data = schema_validator.convert_to_format(data_dict, 'alpaca')

        # 质量检查
        pii_result = quality_checker.detect_pii(reorganized_text)  # 检测PII信息
        toxicity_score = quality_checker.check_toxicity(reorganized_text)  # 检测毒性内容

        # 构建质量信息
        quality_info = {
            'toxicity_score': toxicity_score,  # 毒性得分
            'text_length': len(reorganized_text),  # 文本长度
            'cleaned': toxicity_score == 0 and not pii_result,  # 是否干净（无毒性和PII）
            'file_name': file.filename,  # 文件名
            'file_size': len(file.read()) if hasattr(file, 'read') else 0  # 文件大小
        }

        # 返回处理结果
        return jsonify({
            'success': True,
            'result': validated_data,  # 处理后的结果
            'pii_detected': pii_result,  # 检测到的PII信息
            'quality_info': quality_info  # 质量信息
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    """
    运行Flask应用
    
    启动Web服务器，监听所有网络接口的5000端口
    """
    app.run(debug=False, host='0.0.0.0', port=5000)