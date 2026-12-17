import json
import hashlib

from mitmproxy import http

from handlers import filters

shop = {
    "shop": {
        "Black Knight": {
            "id": "CID_035_Athena_Commando_M_Medieval",
            "mtx": 2000,
            "name": "Black Knight",
            "backendType": "AthenaCharacter",
            "type": "Outfits",
        },
        "Renegade Raider": {
            "id": "CID_028_Athena_Commando_F",
            "mtx": 1200,
            "name": "Renegade Raider",
            "backendType": "AthenaCharacter",
            "type": "Outfits",
        },
        "Stellar Axe": {
            "id": "Pickaxe_ID_116_Celestial",
            "mtx": 1200,
            "name": "Stellar Axe",
            "backendType": "AthenaPickaxe",
            "type": "Pickaxes"
        },
        "The Axe of Champions": {
            "id": "Pickaxe_ID_376_FNCS",
            "mtx": 1200,
            "name": "The Axe of Champions",
            "backendType": "AthenaPickaxe",
            "type": "Pickaxes"
        },
        "Floss": {
            "id": "EID_Floss",
            "mtx": 500,
            "name": "Floss",
            "backendType": "AthenaDance",
            "type": "Emotes"
        },
        "Fresh": {
            "id": "EID_SaltyBrim_Intro",
            "mtx": 500,
            "name": "Sonic Cheat",
            "backendType": "AthenaDance",
            "type": "Emotes"
        },
        "Scenario": {
            "id": "EID_KPopDance03",
            "mtx": 500,
            "name": "Scenario",
            "backendType": "AthenaDance",
            "type": "Emotes"
        },
        "Take The L": {
            "id": "EID_TakeTheL",
            "mtx": 500,
            "name": "Take The L",
            "backendType": "AthenaDance",
            "type": "Emotes"
        }
    }
}

@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url

    if url.endswith("/fortnite/api/storefront/v2/catalog"):
        try:
            response_text = flow.response.content.decode('utf-8')
            data = json.loads(response_text)

            if not isinstance(data, dict) or "storefronts" not in data:
                return

            for storefront in data["storefronts"]:
                if storefront.get("name") == "BRWeeklyStorefront":
                    storefront["name"] = "BRSeason21"
                    
                    storefront["catalogEntries"] = []
                    
                    cosmetics = shop.get("shop", {})
                    
                    for cosmetic_id, cosmetic_data in cosmetics.items():
                        id = cosmetic_data.get('id', '')
                        mtx = cosmetic_data.get('mtx', 0)
                        name = cosmetic_data.get('name', '')
                        backendType = cosmetic_data.get('backendType', '')
                        type = cosmetic_data.get('type', '')
                        
                        offerIdHash = hashlib.sha256(id.encode()).hexdigest()
                        offerId = f"v2:/{offerIdHash}"
                        
                        new_entry = {
                            "devName": f"[VIRTUAL]1 x {name} for {mtx} MtxCurrency",
                            "offerId": offerId,
                            "fulfillmentIds": [],
                            "dailyLimit": -1,
                            "weeklyLimit": -1,
                            "monthlyLimit": -1,
                            "categories": [],
                            "prices": [
                                {
                                    "currencyType": "MtxCurrency",
                                    "currencySubType": "",
                                    "regularPrice": mtx,
                                    "dynamicRegularPrice": mtx,
                                    "finalPrice": mtx,
                                    "saleExpiration": "9999-12-31T23:59:59.999Z",
                                    "basePrice": mtx
                                }
                            ],
                            "meta": {
                                "NewDisplayAssetPath": f"/Game/Catalog/NewDisplayAssets/DAv2_{id}.DAv2_{id}",
                                "AnalyticOfferGroupId": "Frosty",
                                "color1": "#fff95b",
                                "color2": "#ff930f",
                                "inDate": "2025-08-12T00:00:00.000Z",
                                "LayoutId": "Frosty.99",
                                "outDate": "0000-00-00T00:00:00.999Z",
                                "templateId": f"{backendType}:{id.lower()}",
                                "textBackgroundColor": "#ff930f",
                                "TileSize": "Size_1_x_1",
                                "webURL": f"/item-shop/{type.lower()}/{name.lower().replace(' ', '-')}",
                                "displayAssetPath": f"/Game/Catalog/DisplayAssets/DA_Featured_{id}.DA_Featured_{id}"
                            },
                            "matchFilter": "",
                            "filterWeight": 0.0,
                            "appStoreId": [],
                            "requirements": [
                                {
                                    "requirementType": "DenyOnItemOwnership",
                                    "requiredId": f"{backendType}:{id.lower()}",
                                    "minQuantity": 1
                                }
                            ],
                            "offerType": "StaticPrice",
                            "giftInfo": {
                                "bIsEnabled": True,
                                "forcedGiftBoxTemplateId": "",
                                "purchaseRequirements": [],
                                "giftRecordIds": []
                            },
                            "refundable": True,
                            "metaInfo": [
                                {
                                    "key": "NewDisplayAssetPath",
                                    "value": f"/OfferCatalog/NewDisplayAssets/DAv2_{id}.DAv2_{id}"
                                },
                                {
                                    "key": "AnalyticOfferGroupId",
                                    "value": "Frosty"
                                },
                                {
                                    "key": "color1",
                                    "value": "#fff95b"
                                },
                                {
                                    "key": "color2",
                                    "value": "#ff930f"
                                },
                                {
                                    "key": "inDate",
                                    "value": "2025-08-12T00:00:00.000Z"
                                },
                                {
                                    "key": "LayoutId",
                                    "value": "Frosty.99"
                                },
                                {
                                    "key": "outDate",
                                    "value": "0000-00-00T00:00:00.999Z"
                                },
                                {
                                    "key": "templateId",
                                    "value": f"{backendType}:{id.lower()}"
                                },
                                {
                                    "key": "textBackgroundColor",
                                    "value": "#ff930f"
                                },
                                {
                                    "key": "TileSize",
                                    "value": "Size_1_x_1"
                                },
                                {
                                    "key": "webURL",
                                    "value": f"/item-shop/{type.lower()}/{name.lower().replace(' ', '-')}"
                                },
                                {
                                    "key": "displayAssetPath",
                                    "value": f"/OfferCatalog/DisplayAssets/DA_Featured_{id}.DA_Featured_{id}"
                                }
                            ],
                            "displayAssetPath": f"/OfferCatalog/DisplayAssets/DA_Featured_{id}",
                            "itemGrants": [
                                {
                                    "templateId": f"{backendType}:{id.lower()}",
                                    "quantity": 1
                                }
                            ],
                            "additionalGrants": [],
                            "sortPriority": -1,
                            "catalogGroupPriority": 0
                        }
                        storefront["catalogEntries"].append(new_entry)
            
            flow.response.status_code = 200
            flow.response.headers["Content-Type"] = "application/json"
            flow.response.content = json.dumps(data).encode('utf-8')
            
        except json.JSONDecodeError:
            pass
        except Exception:
            pass