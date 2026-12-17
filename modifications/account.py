import json
from mitmproxy import http
from handlers import filters


def remove_duplicate_skins(data):
    """Remove duplicate skins from response data"""
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, list):
                seen = set()
                unique_list = []
                for item in value:
                    if isinstance(item, dict):
                        skin_id = item.get('id') or item.get('templateId') or str(item)
                        if skin_id not in seen:
                            seen.add(skin_id)
                            unique_list.append(item)
                    else:
                        if item not in seen:
                            seen.add(item)
                            unique_list.append(item)
                data[key] = unique_list
            elif isinstance(value, dict):
                remove_duplicate_skins(value)
    elif isinstance(data, list):
        seen = set()
        unique_list = []
        for item in data:
            if isinstance(item, dict):
                skin_id = item.get('id') or item.get('templateId') or str(item)
                if skin_id not in seen:
                    seen.add(skin_id)
                    unique_list.append(item)
                    remove_duplicate_skins(item)
            else:
                if item not in seen:
                    seen.add(item)
                    unique_list.append(item)
        data.clear()
        data.extend(unique_list)

    return data

@filters.is_fortnite_agent
def request(self, flow: http.HTTPFlow):
    """Handle account modification requests"""

@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    """Handle account modification responses"""
