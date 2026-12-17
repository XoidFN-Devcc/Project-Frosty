import json
import zlib
from typing import Dict, List, Union, Any

MAGIC_HEADER = b"blul"

JsonInputType = Dict[str, List[Dict[str, Union[str, float, Any]]]]

def compress_json_data(data: JsonInputType) -> bytes:
    json_bytes = json.dumps(data, separators=(',', ':')).encode('utf-8')
    compressed_data = zlib.compress(json_bytes)
    
    original_size = len(json_bytes)
    size_bytes = original_size.to_bytes(4, byteorder="big", signed=False)
    
    return MAGIC_HEADER + size_bytes + compressed_data