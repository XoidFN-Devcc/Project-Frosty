import json
from mitmproxy import http

from handlers import filters


@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url
    method = flow.request.method

    if method != "GET":
        return

    if "versioncheck" not in url:
        return

    flow.response = http.Response.make(
        200,
        '{"type":"NO_UPDATE","version":"++Fortnite+Release-43.00-CL-00000000","allowedVersions":["*"],"message":"You are up to date.","app":"Fortnite"}',
        {"Content-Type": "application/json"},
    )
