import json
from jsonschema import validate, ValidationError

class SchemaValidator:
    def __init__(self):
        self.schemas = {
            'alpaca': {
                'type': 'object',
                'properties': {
                    'instruction': {'type': 'string'},
                    'input': {'type': 'string'},
                    'output': {'type': 'string'}
                },
                'required': ['instruction', 'input', 'output']
            },
            'sharegpt': {
                'type': 'object',
                'properties': {
                    'conversations': {
                        'type': 'array',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'from': {'type': 'string'},
                                'value': {'type': 'string'}
                            },
                            'required': ['from', 'value']
                        }
                    }
                },
                'required': ['conversations']
            }
        }
    
    def validate(self, data, format_type):
        if format_type not in self.schemas:
            raise ValueError(f"Unsupported format type: {format_type}")
        
        try:
            validate(instance=data, schema=self.schemas[format_type])
            return True
        except ValidationError as e:
            return False, str(e)
    
    def convert_to_format(self, data, format_type):
        if format_type == 'alpaca':
            return {
                'instruction': data.get('instruction', ''),
                'input': data.get('input', ''),
                'output': data.get('output', '')
            }
        elif format_type == 'sharegpt':
            return {
                'conversations': data.get('conversations', [])
            }
        else:
            raise ValueError(f"Unsupported format type: {format_type}")