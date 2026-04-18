import re
from typing import List, Dict, Tuple

class CodeBlockRecognizer:
    def __init__(self):
        """
        初始化代码块识别器
        """
        self.language_patterns = {
            'python': {
                'keywords': ['def', 'class', 'import', 'from', 'if', 'else', 'elif', 'for', 'while', 'with', 'try', 'except', 'finally', 'return', 'yield', 'lambda', 'pass', 'break', 'continue'],
                'comments': ['#'],
                'indentation': 4,
                'quotes': ['"""', "'''"]
            },
            'javascript': {
                'keywords': ['function', 'const', 'let', 'var', 'if', 'else', 'for', 'while', 'do', 'switch', 'case', 'default', 'return', 'break', 'continue', 'try', 'catch', 'finally', 'import', 'export'],
                'comments': ['//', '/*', '*/'],
                'indentation': 2,
                'quotes': ['"', "'"]
            },
            'java': {
                'keywords': ['public', 'private', 'protected', 'class', 'interface', 'extends', 'implements', 'import', 'package', 'if', 'else', 'for', 'while', 'do', 'switch', 'case', 'default', 'return', 'break', 'continue', 'try', 'catch', 'finally', 'static', 'final'],
                'comments': ['//', '/*', '*/'],
                'indentation': 4,
                'quotes': ['"']
            },
            'c': {
                'keywords': ['int', 'float', 'double', 'char', 'void', 'if', 'else', 'for', 'while', 'do', 'switch', 'case', 'default', 'return', 'break', 'continue', 'typedef', 'struct', 'union', 'enum', 'const', 'static', 'extern'],
                'comments': ['//', '/*', '*/'],
                'indentation': 4,
                'quotes': ['"']
            },
            'cpp': {
                'keywords': ['int', 'float', 'double', 'char', 'void', 'if', 'else', 'for', 'while', 'do', 'switch', 'case', 'default', 'return', 'break', 'continue', 'class', 'namespace', 'using', 'template', 'public', 'private', 'protected', 'virtual', 'override'],
                'comments': ['//', '/*', '*/'],
                'indentation': 4,
                'quotes': ['"']
            },
            'go': {
                'keywords': ['package', 'import', 'func', 'var', 'const', 'type', 'struct', 'interface', 'if', 'else', 'for', 'range', 'switch', 'case', 'default', 'return', 'break', 'continue', 'defer', 'go', 'select'],
                'comments': ['//'],
                'indentation': 4,
                'quotes': ['"']
            },
            'rust': {
                'keywords': ['fn', 'let', 'const', 'mut', 'if', 'else', 'for', 'while', 'loop', 'match', 'return', 'break', 'continue', 'struct', 'enum', 'trait', 'impl', 'use', 'mod', 'pub', 'private'],
                'comments': ['//', '/*', '*/'],
                'indentation': 4,
                'quotes': ['"']
            },
            'html': {
                'keywords': ['<!DOCTYPE', '<html', '<head', '<body', '<div', '<span', '<p', '<h1', '<h2', '<h3', '<h4', '<h5', '<h6', '<a', '<img', '<script', '<style', '<table', '<tr', '<td'],
                'comments': ['<!--', '-->'],
                'indentation': 2,
                'quotes': ['"']
            },
            'css': {
                'keywords': ['body', 'div', 'span', 'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'a', 'img', 'table', 'tr', 'td', 'class', 'id', 'margin', 'padding', 'border', 'color', 'background', 'font', 'display', 'position'],
                'comments': ['/*', '*/'],
                'indentation': 2,
                'quotes': ['"']
            },
            'sql': {
                'keywords': ['SELECT', 'FROM', 'WHERE', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER', 'TABLE', 'VIEW', 'INDEX', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER', 'GROUP', 'ORDER', 'BY', 'HAVING', 'LIMIT', 'OFFSET'],
                'comments': ['--', '/*', '*/'],
                'indentation': 2,
                'quotes': ['"', "'"]
            }
        }

    def recognize_code_blocks(self, text: str) -> List[Dict]:
        """
        识别文本中的代码块
        
        Args:
            text: 输入文本
            
        Returns:
            代码块列表
        """
        code_blocks = []
        lines = text.split('\n')
        current_block = []
        in_code_block = False
        block_start = 0

        for i, line in enumerate(lines):
            # 检查代码围栏
            if line.strip().startswith('```'):
                if in_code_block:
                    # 代码块结束
                    code_content = '\n'.join(current_block)
                    language = self._detect_language(code_content)
                    code_blocks.append({
                        'start_line': block_start,
                        'end_line': i,
                        'content': code_content,
                        'language': language,
                        'confidence': self._calculate_confidence(code_content, language)
                    })
                    current_block = []
                    in_code_block = False
                else:
                    # 代码块开始
                    current_block = []
                    block_start = i
                    in_code_block = True
            elif in_code_block:
                current_block.append(line)
            else:
                # 检查未使用代码围栏的代码块
                if self._is_code_line(line):
                    if not in_code_block:
                        current_block = [line]
                        block_start = i
                        in_code_block = True
                    else:
                        current_block.append(line)
                elif in_code_block and not self._is_code_line(line):
                    # 代码块结束
                    code_content = '\n'.join(current_block)
                    language = self._detect_language(code_content)
                    code_blocks.append({
                        'start_line': block_start,
                        'end_line': i - 1,
                        'content': code_content,
                        'language': language,
                        'confidence': self._calculate_confidence(code_content, language)
                    })
                    current_block = []
                    in_code_block = False

        # 处理文件末尾的代码块
        if in_code_block:
            code_content = '\n'.join(current_block)
            language = self._detect_language(code_content)
            code_blocks.append({
                'start_line': block_start,
                'end_line': len(lines) - 1,
                'content': code_content,
                'language': language,
                'confidence': self._calculate_confidence(code_content, language)
            })

        return code_blocks

    def _is_code_line(self, line: str) -> bool:
        """
        判断一行是否为代码
        
        Args:
            line: 行文本
            
        Returns:
            是否为代码行
        """
        # 空行不是代码
        if not line.strip():
            return False
        
        # 检查缩进模式
        indent_count = len(line) - len(line.lstrip())
        if indent_count in [2, 4, 8]:
            return True
        
        # 检查关键字
        for lang, patterns in self.language_patterns.items():
            for keyword in patterns['keywords']:
                if line.strip().startswith(keyword):
                    return True
        
        # 检查特殊字符
        special_chars = ['=', ':', ';', '{', '}', '(', ')', '[', ']', '+', '-', '*', '/', '%', '&', '|', '!', '<', '>', '==', '!=', '<=', '>=']
        for char in special_chars:
            if char in line:
                return True
        
        return False

    def _detect_language(self, code: str) -> str:
        """
        检测代码语言
        
        Args:
            code: 代码内容
            
        Returns:
            语言名称
        """
        scores = {}
        for lang, patterns in self.language_patterns.items():
            score = 0
            
            # 关键字匹配
            for keyword in patterns['keywords']:
                if keyword in code:
                    score += 1
            
            # 注释风格匹配
            for comment in patterns['comments']:
                if comment in code:
                    score += 0.5
            
            # 缩进模式匹配
            lines = code.split('\n')
            indent_scores = []
            for line in lines:
                if line.strip():
                    indent = len(line) - len(line.lstrip())
                    if indent == patterns['indentation']:
                        indent_scores.append(1)
                    elif abs(indent - patterns['indentation']) <= 2:
                        indent_scores.append(0.5)
            if indent_scores:
                score += sum(indent_scores) / len(indent_scores)
            
            scores[lang] = score
        
        if scores:
            return max(scores, key=scores.get)
        return 'unknown'

    def _calculate_confidence(self, code: str, language: str) -> float:
        """
        计算语言检测的置信度
        
        Args:
            code: 代码内容
            language: 检测到的语言
            
        Returns:
            置信度 (0-1)
        """
        if language == 'unknown':
            return 0.0
        
        patterns = self.language_patterns.get(language, {})
        score = 0
        total_possible = 0
        
        # 关键字匹配
        if 'keywords' in patterns:
            total_possible += len(patterns['keywords'])
            for keyword in patterns['keywords']:
                if keyword in code:
                    score += 1
        
        # 注释风格匹配
        if 'comments' in patterns:
            total_possible += len(patterns['comments'])
            for comment in patterns['comments']:
                if comment in code:
                    score += 1
        
        # 缩进模式匹配
        if 'indentation' in patterns:
            lines = code.split('\n')
            code_lines = [line for line in lines if line.strip()]
            if code_lines:
                total_possible += len(code_lines)
                for line in code_lines:
                    indent = len(line) - len(line.lstrip())
                    if indent == patterns['indentation']:
                        score += 1
        
        if total_possible > 0:
            return min(1.0, score / total_possible)
        return 0.0

    def format_code_block(self, code: str, language: str) -> str:
        """
        格式化代码块
        
        Args:
            code: 代码内容
            language: 语言名称
            
        Returns:
            格式化后的代码块
        """
        if not code:
            return code
        
        # 使用代码围栏
        fence = '```'
        return f"{fence}{language}\n{code}\n{fence}"

    def extract_code_blocks(self, text: str) -> Tuple[str, List[Dict]]:
        """
        从文本中提取代码块
        
        Args:
            text: 输入文本
            
        Returns:
            (清理后的文本, 代码块列表)
        """
        code_blocks = self.recognize_code_blocks(text)
        cleaned_text = text
        
        # 按行号倒序处理，避免影响后续行号
        for block in sorted(code_blocks, key=lambda x: x['start_line'], reverse=True):
            lines = cleaned_text.split('\n')
            # 移除代码块
            del lines[block['start_line']:block['end_line'] + 1]
            cleaned_text = '\n'.join(lines)
        
        return cleaned_text, code_blocks

    def insert_code_blocks(self, text: str, code_blocks: List[Dict]) -> str:
        """
        将代码块插回文本
        
        Args:
            text: 清理后的文本
            code_blocks: 代码块列表
            
        Returns:
            包含代码块的文本
        """
        lines = text.split('\n')
        
        # 按行号正序处理
        for block in sorted(code_blocks, key=lambda x: x['start_line']):
            formatted_code = self.format_code_block(block['content'], block['language'])
            # 在指定位置插入代码块
            lines.insert(block['start_line'], formatted_code)
        
        return '\n'.join(lines)