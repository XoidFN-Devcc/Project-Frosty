import json
import re

from mitmproxy import http

from handlers import filters

@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url
    method = flow.request.method

    if "/fortnite/tracks/activeBy/" in url and method == "GET":
        try:
            data = json.loads(flow.response.text)

            if isinstance(data, dict):
                for track in data.get("tracks", []):
                    if isinstance(track, dict) and "divisionCount" in track:
                        track["divisionCount"] = 17

                flow.response.text = json.dumps(data)

            elif isinstance(data, list):
                for track in data:
                    if isinstance(track, dict) and "divisionCount" in track:
                        track["divisionCount"] = 17

                flow.response.text = json.dumps(data)
            else:
                pass

        except Exception:
            pass