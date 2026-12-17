import json

from mitmproxy import http

from handlers import filters
from handlers.languages import get_localized_text

@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url
    method = flow.request.method

    if url.endswith("/api/v1/fortnite-br/channel/motd/target") and method == "POST":
        data = json.loads(flow.request.text)

        tags = data.get("tags", []) 
        
        placements = []
        for i, tag in enumerate(tags):
            placements.append({
                "trackingId": "Frosty",
                "tag": tag, 
                "locations": [],
                "position": 0
            })

        title, body = get_localized_text()
        
        response = {
            "contentItems": [
                {
                    "contentHash": "Frosty",
                    "contentSchemaName": "DynamicMotd",
                    "contentFields": {
                        "FullScreenTitle": title,
                        "FullScreenBody": body,
                        "TeaserTitle": title,
                        "FullScreenBackground": {
                            "Image": [
                                {
                                    "width": 1920,
                                    "height": 1080,
                                    "url": "https://github.com/XoidFN-Devcc/Project-Frosty/blob/main/MOTD.png?raw=true"
                                },
                                {
                                    "width": 960,
                                    "height": 540,
                                    "url": "https://github.com/XoidFN-Devcc/Project-Frosty/blob/main/MOTD.png?raw=true"
                                }
                            ],
                            "_type": "FullScreenBackground"
                        },
                        "TeaserBackground": {
                            "Image": [
                                {
                                    "width": 720,
                                    "height": 400,
                                    "url": "https://github.com/XoidFN-Devcc/Project-Frosty/blob/main/MOTD.png?raw=true"
                                }
                            ],
                            "_type": "TeaserBackground"
                        },
                        "VerticalTextLayout": False
                    },
                    "placements": placements 
                }
            ],
            "tcId": "Frosty"
        }

        flow.response.text = json.dumps(response)
        flow.response.headers["Content-Type"] = "application/json"