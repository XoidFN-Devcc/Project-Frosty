import json
from datetime import datetime

from mitmproxy import http

from handlers import filters
from handlers.languages import get_localized_text, set_locale_from_flow, SHARED_STATE

@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url
    method = flow.request.method

    if url.endswith("/content/api/pages/fortnite-game/") and method == "GET":
        set_locale_from_flow(flow)

        locale = SHARED_STATE.get("fortnite_game_locale", "en-US")

        title, body = get_localized_text()

        data = json.loads(flow.response.get_text())

        data['dynamicbackgrounds'] = {
            "backgrounds": {
                "backgrounds": [
                    {
                        "backgroundimage": "https://github.com/XoidFN-Devcc/Project-Frosty/blob/main/Lobby_Background.png?raw=true",
                        "stage": "defaultnotris",
                        "_type": "DynamicBackground",
                        "key": "lobby"
                    }
                ],
                "_type": "DynamicBackgroundList"
            },
            "_title": "dynamicbackgrounds",
            "_noIndex": False,
            "_activeDate": "2023-05-02T07:30:00.000Z",
            "lastModified": datetime.utcnow().isoformat() + "Z",
            "_locale": locale,
            "_templateName": "FortniteGameDynamicBackgrounds"
        }

        data["emergencynoticev2"] = {
            "_title": "emergencynoticev2",
            "_noIndex": False,
            "emergencynotices": {
                "_type": "Emergency Notices",
                "emergencynotices": [
                    {
                        "gamemodes": [],
                        "hidden": False,
                        "_type": "CommonUI Emergency Notice Base",
                        "title": title,
                        "body": body,
                    }
                ]
            },
            "_title": "emergencynoticev2",
            "_noIndex": False,
            "_activeDate": "2023-09-26T03:00:00.000Z",
            "lastModified": datetime.utcnow().isoformat() + "Z",
            "_locale": locale,
            "_templateName": "FortniteGameMOTD"
        }

        data["mpItemShop"] = {
            "_activeDate": "2025-08-12T20:54:08.319Z",
            "_locale": locale,
            "_metaTags": "",
            "_noIndex": False,
            "_suggestedPrefetch": [],
            "_templateName": "FortniteGameMPItemShop",
            "_title": "mp-item-shop",
            "lastModified": datetime.utcnow().isoformat() + "Z",
            "shopData": {
                "_type": "MP Item Shop - Data Root",
                "sections": [
                    {
                        "_type": "MP Item Shop - Section",
                        "displayName": "Frosty",
                        "metadata": {
                            "_type": "MP Item Shop - Section Metadata",
                            "background": {
                                "_type": "MP Item Shop - Background",
                                "customTexture": "https://github.com/XoidFN-Devcc/Project-Frosty/blob/main/Lobby_Background.png?raw=true",
                                "type": "Light"
                            },
                            "offerGroups": [
                                {
                                    "_type": "MP Item Shop - Row",
                                    "bUseWidePreview": False,
                                    "displayType": "tileGrid",
                                    "metadata": {
                                        "_type": "MP Item Shop - Offer Group Metadata"
                                    },
                                    "offerGroupId": "99",
                                    "stackRanks": [
                                        {
                                            "_type": "MP Item Shop - Stack Rank",
                                            "context": "battleRoyale",
                                            "productTag": "Product.BR",
                                            "stackRankValue": 99,
                                            "startDate": "2023-01-01T00:00:00.000Z"
                                        }
                                    ]
                                }
                            ],
                            "showIneligibleOffers": "always",
                            "stackRanks": [
                                {
                                    "_type": "MP Item Shop - Stack Rank",
                                    "context": "battleRoyale",
                                    "productTag": "Product.BR",
                                    "stackRankValue": 193,
                                    "startDate": "2025-08-11T00:00:00.000Z"
                                },
                                {
                                    "_type": "MP Item Shop - Stack Rank",
                                    "context": "juno",
                                    "productTag": "Product.Juno",
                                    "stackRankValue": 195,
                                    "startDate": "2025-08-11T00:00:00.000Z"
                                },
                                {
                                    "_type": "MP Item Shop - Stack Rank",
                                    "context": "delMar",
                                    "productTag": "Product.DelMar",
                                    "stackRankValue": 191,
                                    "startDate": "2025-08-11T00:00:00.000Z"
                                },
                                {
                                    "_type": "MP Item Shop - Stack Rank",
                                    "context": "sparks",
                                    "productTag": "Product.Sparks",
                                    "stackRankValue": 192,
                                    "startDate": "2025-08-11T00:00:00.000Z"
                                }
                            ]
                        },
                        "sectionID": "Frosty"
                    }
                ]
            }
        }

        flow.response.text = json.dumps(data)