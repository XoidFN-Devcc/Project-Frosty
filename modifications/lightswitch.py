import json

from mitmproxy import http

from handlers import filters

@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url
    method = flow.request.method

    if url.endswith("/lightswitch/api/service/bulk/status?serviceId=Fortnite") and method == "GET":
        response = [
            {
                "serviceInstanceId": "fortnite",
                "status": "UP",
                "message": "Fortnite is online",
                "maintenanceUri": None,
                "overrideCatalogIds": [
                    "a7f138b2e51945ffbfdacc1af0541053"
                ],
                "allowedActions": [
                    "PLAY",
                    "DOWNLOAD"
                ],
                "banned": False,
                "launcherInfoDTO": {
                    "appName": "Fortnite",
                    "catalogItemId": "4fe75bbc5a674f4f9b356b5c90567da5",
                    "namespace": "fn"
                }
            }
        ]

        flow.response = http.Response.make(
            200,
            json.dumps(response),
            {"Content-Type": "application/json"}
        )