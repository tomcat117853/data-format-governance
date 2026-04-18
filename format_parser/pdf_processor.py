import PyPDF2
import os
import cv2
import numpy as np
from PIL import Image
from io import BytesIO
from .layout_analyzer import LayoutAnalyzer

class PDFProcessor:
    def __init__(self):
        """初始化PDF处理器"""
        self.layout_analyzer = LayoutAnalyzer()

    def process_pdf(self, pdf_path):
        """
        处理PDF文件，支持PDF 1.0-2.0版本，区分扫描件和数字PDF
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            提取的文本内容
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")

        try:
            # 打开PDF文件
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                
                # 检测PDF版本
                pdf_version = self._detect_pdf_version(reader)
                print(f"检测到PDF版本: {pdf_version}")
                
                # 检测是否为扫描件
                is_scanned = self._detect_scanned_pdf(reader)
                print(f"是否为扫描件: {is_scanned}")
                
                # 根据类型选择处理方式
                if is_scanned:
                    return self._process_scanned_pdf(reader)
                else:
                    return self._process_digital_pdf(reader)
        
        except PyPDF2.errors.PdfReadError as e:
            print(f"PDF读取错误: {e}")
            # 尝试作为扫描件处理
            return self._process_as_scanned(pdf_path)
        except Exception as e:
            print(f"处理PDF时出错: {e}")
            return ""

    def _detect_pdf_version(self, reader):
        """
        检测PDF版本
        
        Args:
            reader: PyPDF2 PdfReader对象
            
        Returns:
            PDF版本字符串
        """
        try:
            # 从PDF头部获取版本信息
            with open(reader.stream.name, 'rb') as f:
                header = f.read(1024).decode('ascii', errors='ignore')
                if '%PDF-1.0' in header:
                    return '1.0'
                elif '%PDF-1.1' in header:
                    return '1.1'
                elif '%PDF-1.2' in header:
                    return '1.2'
                elif '%PDF-1.3' in header:
                    return '1.3'
                elif '%PDF-1.4' in header:
                    return '1.4'
                elif '%PDF-1.5' in header:
                    return '1.5'
                elif '%PDF-1.6' in header:
                    return '1.6'
                elif '%PDF-1.7' in header:
                    return '1.7'
                elif '%PDF-2.0' in header:
                    return '2.0'
                else:
                    return 'Unknown'
        except:
            return 'Unknown'

    def _detect_scanned_pdf(self, reader):
        """
        检测是否为扫描件PDF
        
        Args:
            reader: PyPDF2 PdfReader对象
            
        Returns:
            bool: 是否为扫描件
        """
        try:
            # 方法1: 检查文本提取量
            text_count = 0
            for page_num in range(min(3, len(reader.pages))):  # 只检查前3页
                page = reader.pages[page_num]
                text = page.extract_text()
                if text:
                    text_count += len(text.strip())
            
            # 如果前3页提取的文本很少，可能是扫描件
            if text_count < 100:
                return True
            
            # 方法2: 检查是否包含图像
            for page_num in range(min(3, len(reader.pages))):
                page = reader.pages[page_num]
                if '/XObject' in page['/Resources']:
                    xobjects = page['/Resources']['/XObject'].get_object()
                    for obj in xobjects.values():
                        if obj.get('/Subtype') == '/Image':
                            return True
            
            return False
        except:
            return False

    def _process_digital_pdf(self, reader):
        """
        处理数字PDF（可直接提取文本）
        
        Args:
            reader: PyPDF2 PdfReader对象
            
        Returns:
            提取的文本内容
        """
        text = []
        for page_num in range(len(reader.pages)):
            try:
                page = reader.pages[page_num]
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
            except Exception as e:
                print(f"处理第{page_num+1}页时出错: {e}")
                continue
        
        return '\n'.join(text)

    def _process_scanned_pdf(self, reader):
        """
        处理扫描件PDF（需要OCR）
        
        Args:
            reader: PyPDF2 PdfReader对象
            
        Returns:
            提取的文本内容
        """
        text = []
        for page_num in range(len(reader.pages)):
            try:
                page = reader.pages[page_num]
                # 将页面转换为图像
                images = self._page_to_images(page)
                for img in images:
                    # 这里应该调用OCR引擎，暂时返回占位符
                    # 实际使用时需要集成PaddleOCR等
                    img_text = f"[OCR结果 - 第{page_num+1}页]"
                    text.append(img_text)
            except Exception as e:
                print(f"处理扫描件第{page_num+1}页时出错: {e}")
                continue
        
        return '\n'.join(text)

    def _process_as_scanned(self, pdf_path):
        """
        当PDF读取失败时，尝试作为扫描件处理
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            提取的文本内容
        """
        try:
            # 这里可以集成其他PDF处理库或OCR工具
            print(f"尝试作为扫描件处理: {pdf_path}")
            return f"[扫描件处理结果]\n文件: {pdf_path}"
        except Exception as e:
            print(f"处理失败: {e}")
            return ""

    def _page_to_images(self, page):
        """
        将PDF页面转换为图像
        
        Args:
            page: PDF页面对象
            
        Returns:
            图像列表
        """
        images = []
        try:
            # 这里需要使用pdf2image库，暂时返回空列表
            # 实际使用时需要安装并使用pdf2image
            pass
        except Exception as e:
            print(f"转换页面为图像时出错: {e}")
        
        return images

    def get_pdf_info(self, pdf_path):
        """
        获取PDF文件信息
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            包含PDF信息的字典
        """
        info = {
            'path': pdf_path,
            'exists': os.path.exists(pdf_path),
            'size': os.path.getsize(pdf_path) if os.path.exists(pdf_path) else 0,
            'version': 'Unknown',
            'is_scanned': False,
            'page_count': 0
        }
        
        if info['exists']:
            try:
                with open(pdf_path, 'rb') as file:
                    reader = PyPDF2.PdfReader(file)
                    info['version'] = self._detect_pdf_version(reader)
                    info['is_scanned'] = self._detect_scanned_pdf(reader)
                    info['page_count'] = len(reader.pages)
            except Exception as e:
                print(f"获取PDF信息时出错: {e}")
        
        return info

    def analyze_layout(self, pdf_path, page_num=0):
        """
        分析PDF页面的版面布局
        
        Args:
            pdf_path: PDF文件路径
            page_num: 页码（从0开始）
            
        Returns:
            版面分析结果
        """
        return self.layout_analyzer.analyze_layout(pdf_path, page_num)

    def extract_text_by_layout(self, pdf_path):
        """
        根据版面布局提取文本
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            提取的文本内容
        """
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = []
                
                for page_num in range(len(reader.pages)):
                    # 分析版面布局
                    layout_result = self.analyze_layout(pdf_path, page_num)
                    
                    # 提取文本区域内容
                    page_text = self.layout_analyzer.extract_text_by_region(layout_result)
                    if page_text:
                        text.append(page_text)
                
                return '\n'.join(text)
        except Exception as e:
            print(f"按版面布局提取文本时出错: {e}")
            # 回退到普通文本提取
            return self.process_pdf(pdf_path)