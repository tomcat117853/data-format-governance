import cv2
import numpy as np
from PIL import Image
from io import BytesIO
import os

try:
    from paddleocr import PaddleOCR
except ImportError:
    print("PaddleOCR not installed, will use fallback OCR")

try:
    import pytesseract
except ImportError:
    print("Tesseract not installed, will use fallback OCR")

class OCRProcessor:
    def __init__(self):
        """
        初始化OCR处理器，支持多引擎
        """
        self.ocr_engines = {}
        self._init_engines()

    def _init_engines(self):
        """
        初始化OCR引擎
        """
        # 尝试初始化PaddleOCR
        try:
            self.ocr_engines['paddle'] = PaddleOCR(
                use_angle_cls=True,
                lang='ch'
            )
            print("PaddleOCR initialized successfully")
        except Exception as e:
            print(f"Failed to initialize PaddleOCR: {e}")
        
        # 尝试初始化Tesseract
        try:
            # 检查Tesseract是否可用
            if 'pytesseract' in globals():
                test_image = Image.new('RGB', (100, 100), color='white')
                pytesseract.image_to_string(test_image)
                self.ocr_engines['tesseract'] = 'available'
                print("Tesseract initialized successfully")
        except Exception as e:
            print(f"Failed to initialize Tesseract: {e}")

    def process_image(self, image_path):
        """
        处理图像文件，使用多引擎进行OCR
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            提取的文本
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图像文件不存在: {image_path}")

        # 尝试使用不同的OCR引擎
        for engine_name, engine in self.ocr_engines.items():
            try:
                if engine_name == 'paddle':
                    return self._process_with_paddle(image_path)
                elif engine_name == 'tesseract':
                    return self._process_with_tesseract(image_path)
            except Exception as e:
                print(f"{engine_name} OCR failed: {e}")
                continue

        # 如果所有引擎都失败，使用备用方法
        return self._process_with_fallback(image_path)

    def _process_with_paddle(self, image_path):
        """
        使用PaddleOCR处理图像
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            提取的文本
        """
        if 'paddle' not in self.ocr_engines:
            raise Exception("PaddleOCR not initialized")

        ocr = self.ocr_engines['paddle']
        result = ocr.ocr(image_path, cls=True)
        
        text = []
        for line in result:
            if line:
                for word_info in line:
                    if len(word_info) >= 2:
                        text.append(word_info[1][0])
        
        return ' '.join(text)

    def _process_with_tesseract(self, image_path):
        """
        使用Tesseract处理图像
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            提取的文本
        """
        if 'tesseract' not in self.ocr_engines:
            raise Exception("Tesseract not initialized")

        image = Image.open(image_path)
        text = pytesseract.image_to_string(image, lang='chi_sim+eng')
        return text

    def _process_with_fallback(self, image_path):
        """
        备用OCR方法
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            提取的文本
        """
        print("Using fallback OCR")
        # 这里可以实现简单的字符识别或返回占位符
        return f"[OCR结果 - 图像: {os.path.basename(image_path)}]"

    def process_image_from_bytes(self, image_bytes):
        """
        从字节数据处理图像
        
        Args:
            image_bytes: 图像字节数据
            
        Returns:
            提取的文本
        """
        try:
            # 将字节数据转换为图像
            image = Image.open(BytesIO(image_bytes))
            
            # 保存为临时文件
            temp_path = 'temp_ocr_image.png'
            image.save(temp_path)
            
            # 处理图像
            text = self.process_image(temp_path)
            
            # 清理临时文件
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            return text
        except Exception as e:
            print(f"处理图像字节数据时出错: {e}")
            return ""

    def process_pdf_page(self, page):
        """
        处理PDF页面（需要先转换为图像）
        
        Args:
            page: PDF页面对象
            
        Returns:
            提取的文本
        """
        try:
            # 这里需要使用pdf2image库将PDF页面转换为图像
            # 暂时返回占位符
            return "[PDF页面OCR结果]"
        except Exception as e:
            print(f"处理PDF页面时出错: {e}")
            return ""

    def get_available_engines(self):
        """
        获取可用的OCR引擎
        
        Returns:
            可用引擎列表
        """
        return list(self.ocr_engines.keys())

    def set_language(self, language):
        """
        设置OCR语言
        
        Args:
            language: 语言代码
        """
        # 重新初始化PaddleOCR以更改语言
        try:
            self.ocr_engines['paddle'] = PaddleOCR(
                use_angle_cls=True,
                lang=language,
                use_gpu=False
            )
            print(f"PaddleOCR language set to: {language}")
        except Exception as e:
            print(f"Failed to set language: {e}")

    def batch_process(self, image_paths):
        """
        批量处理图像
        
        Args:
            image_paths: 图像路径列表
            
        Returns:
            提取的文本列表
        """
        results = []
        for image_path in image_paths:
            try:
                text = self.process_image(image_path)
                results.append(text)
            except Exception as e:
                print(f"处理 {image_path} 时出错: {e}")
                results.append("")
        return results