import json
from datetime import datetime
import os
from pathlib import Path
import shutil

from mitmproxy import http

from handlers import filters

def get_profile_dir(accountId):
    return Path("profiles") / accountId

def get_template_dir():
    return Path("profiles") / "templateId"

def get_file_path(accountId, filename, use_template=False):
    if use_template:
        return get_template_dir() / filename
    return get_profile_dir(accountId) / filename

def copy_template_files(accountId, deploymentId, currentTime):
    template_dir = get_template_dir()
    account_dir = get_profile_dir(accountId)

    account_dir.mkdir(parents=True, exist_ok=True)

    loadout = "activeLoadoutGroup.json"

    try:
        if template_dir.is_dir():
            for item in os.listdir(template_dir):
                if item != loadout:
                    s = template_dir / item
                    d = account_dir / item
                    if s.is_file():
                        shutil.copy2(s, d)

        loadout_account_path = account_dir / loadout

        if template_dir.is_dir() and (template_dir / loadout).is_file():
            shutil.copy2(template_dir / loadout, loadout_account_path)

        if loadout_account_path.exists():
            with open(loadout_account_path, 'r') as f:
                loadout_data = json.load(f)

            if loadout_data.get("deploymentId") in ["", None]:
                loadout_data["deploymentId"] = deploymentId
            if loadout_data.get("accountId") in ["", None]:
                loadout_data["accountId"] = accountId

            if loadout_data.get("creationTime") in ["", None]:
                loadout_data["creationTime"] = currentTime

            loadout_data["updatedTime"] = currentTime

            with open(loadout_account_path, mode="w") as fs:
                json.dump(loadout_data, fs, indent=2)

            return True
        return False
    except Exception:
        return False

def load_data_file(accountId, filename, default_data, deploymentId=None, currentTime=None):
    account_dir = get_profile_dir(accountId)
    account_config_path = account_dir / filename

    if filename == "activeLoadoutGroup.json" and not account_config_path.is_file():
        copy_template_files(accountId, deploymentId, currentTime)

    if not account_config_path.is_file() and filename != "activeLoadoutGroup.json":
        if not account_dir.is_dir():
            account_dir.mkdir(parents=True, exist_ok=True)

    try:
        with open(account_config_path, 'r') as f:
            data = json.load(f)
        return data, True
    except (FileNotFoundError, json.JSONDecodeError):
        return default_data.copy(), False

def save_data_file(data, accountId, filename, file_exists=True):
    config_path = get_file_path(accountId, filename)

    config_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(config_path, mode="w") as fs:
            json.dump(data, fs, indent=2)
        return True
    except Exception:
        return False

def load_frosty_gift_status(accountId):
    default_status = {"hasGifted": False}
    return load_data_file(accountId, "frostyGift.json", default_status)

def save_frosty_gift_status(accountId):
    data = {"hasGifted": True}
    return save_data_file(data, accountId, "frostyGift.json")

def load_all_config(accountId, deploymentId, currentTime):
    activeLoadoutGroup, _ = load_data_file(
        accountId,
        "activeLoadoutGroup.json",
        {"loadouts": {}, "shuffleType": "DISABLED"},
        deploymentId,
        currentTime
    )
    loadouts, _ = load_data_file(
        accountId,
        "loadoutGroupPresets.json",
        {}
    )
    saved_status, _ = load_data_file(
        accountId,
        "savedStatus.json",
        {"favorite": [], "archived": []}
    )
    return {
        "activeLoadoutGroup": activeLoadoutGroup,
        "loadouts": loadouts,
        "archived": saved_status
    }

def build_athena_profile_items(self, accountId, deploymentId, currentTime):
    if not hasattr(self, 'athena'):
        self.athena = {}
    
    if not hasattr(self, 'athena_stats') or not self.athena_stats:
        past_seasons = []
        for i in range(1, 101):
            past_seasons.append({
                "seasonNumber": i,
                "numWins": 10000,
                "seasonXp": 1000000,
                "seasonLevel": 500,
                "bookXp": 1000000,
                "bookLevel": 500,
                "purchasedVIP": True
            })
        
        season_num = getattr(self, 'season_num', 0)
        
        self.athena_stats = {
            "attributes": {
                "level": 999,
                "xp": 0,
                "season_num": season_num,
                "past_seasons": past_seasons
            }
        }
    else:
        season_num = getattr(self, 'season_num', 0)
        self.athena_stats["attributes"]["season_num"] = season_num


    all_config = load_all_config(accountId, deploymentId, currentTime)
    favorites = all_config["archived"]["favorite"]
    archived = all_config["archived"]["archived"]
    saved_loadouts = all_config["loadouts"]
    
    items = {}
    if hasattr(self, 'athena_items') and self.athena_items:
        items.update(self.athena_items)
    
    for presetId, loadout_data in saved_loadouts.items():
        items[presetId] = {
            "templateId": "Loadout:loadout_group",
            "attributes": {
                "loadouts": loadout_data["loadouts"],
                "displayName": loadout_data["displayName"],
                "creationTime": loadout_data.get("creationTime", currentTime),
                "updatedTime": loadout_data.get("updatedTime", currentTime)
            },
            "quantity": 1
        }

    for item_id in items:
        item_attrs = items[item_id].setdefault("attributes", {})
        item_attrs["favorite"] = item_id in favorites
        item_attrs["archived"] = item_id in archived

    items["VictoryCrown_defaultvictorycrown"] = {
        "templateId": "VictoryCrown:defaultvictorycrown",
        "attributes": {
            "victory_crown_account_data": {
                "has_victory_crown": True,
                "data_is_valid_for_mcp": True,
                "total_victory_crowns_bestowed_count": 500,
                "total_royal_royales_achieved_count": 99999
            },
            "max_level_bonus": 0,
            "archived": False,
            "level": 1,
            "item_seen": True,
            "xp": 0,
            "favorite": False
        },
        "quantity": 1
    }

    self.athena = items
    
    return items

@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url
    method = flow.request.method

    if not hasattr(self, 'athena'): self.athena = {}
    if not hasattr(self, 'athena_items'): self.athena_items = {}
    if not hasattr(self, 'common_core_items'): self.common_core_items = {}
    if not hasattr(self, 'profileRevision'): self.profileRevision = 1
    if not hasattr(self, 'athena_stats'): self.athena_stats = {}
    if not hasattr(self, 'season_num'): self.season_num = 0

    user_agent = flow.request.headers.get("User-Agent", "")
    if user_agent.startswith("Fortnite/"):
        try:
            release_part = user_agent.split('+Release-')[1]
            version_string = release_part.split('-')[0]
            season_num = int(version_string.split('.')[0])
            self.season_num = season_num
        except (IndexError, ValueError, TypeError):
            self.season_num = 0

    def extract_url_parts(url):
        parts = url.split("/")
        try:
            if len(parts) > 8 and parts[7] == "locker":
                return parts[6], parts[8]
            if len(parts) > 6:
                return parts[6], parts[8] if len(parts) > 8 else None
        except IndexError:
            return None, None
        return None, None

    deploymentId, accountId = extract_url_parts(url)

    if not accountId:
        return

    currentTime = datetime.utcnow().isoformat() + "Z"

    if "/RemoveGiftBox?profileId=common_core" in url and method == "POST":
        save_frosty_gift_status(accountId)

        self.profileRevision += 1
        currentRevision = self.profileRevision

        response = {
            "profileRevision": currentRevision,
            "profileId": "common_core",
            "profileChangesBaseRevision": currentRevision,
            "profileCommandRevision": currentRevision,
            "profileChanges": [
                {
                    "changeType": "itemRemoved",
                    "itemId": "GiftBox:GB_Cyclone"
                }
            ],
            "serverTime": currentTime
        }

        flow.response = http.Response.make(
            200,
            json.dumps(response),
            {"Content-Type": "application/json"}
        )
        return

    if "/api/locker/v4/" in url and url.endswith("/active-loadout-group") and method == "PUT":
        athenaItemId = "Frosty"
        data = json.loads(flow.request.get_text())
        loadouts = data.get("loadouts", {})
        loadouts = filters.clean_loadout_items(loadouts)

        activeLoadoutGroup, file_exists = load_data_file(
            accountId,
            "activeLoadoutGroup.json",
            {"loadouts": {}, "shuffleType": "DISABLED"},
            deploymentId,
            currentTime
        )

        new_activeLoadoutGroup = {
            "deploymentId": deploymentId,
            "accountId": accountId,
            "athenaItemId": athenaItemId,
            "creationTime": activeLoadoutGroup.get("creationTime", currentTime),
            "updatedTime": currentTime,
            "loadouts": loadouts,
            "shuffleType": data.get("shuffleType", "DISABLED")
        }

        save_data_file(new_activeLoadoutGroup, accountId, "activeLoadoutGroup.json", file_exists)

        response = {
            "deploymentId": deploymentId,
            "accountId": accountId,
            "athenaItemId": athenaItemId,
            "creationTime": new_activeLoadoutGroup["creationTime"],
            "updatedTime": currentTime,
            "loadouts": loadouts,
            "shuffleType": "DISABLED"
        }

        flow.response = http.Response.make(
            200,
            json.dumps(response),
            {"Content-Type": "application/json"}
        )
        return

    if ("/api/locker/v4/" in url and "/loadout-group-preset" in url) and method == "PUT":
        athenaItemId = "Frosty"

        data = json.loads(flow.request.get_text())
        loadouts = data.get("loadouts", {})
        displayName = data.get("displayName", "Saved Loadout 1")

        config_loadouts, file_exists = load_data_file(
            accountId,
            "loadoutGroupPresets.json",
            {}
        )

        base_name = "Frosty"
        existing_indices = []
        for key in config_loadouts.keys():
            if key.startswith(f"{base_name}-"):
                try:
                    index = int(key.split('-')[-1])
                    existing_indices.append(index)
                except ValueError:
                    continue

        next_index = 1
        if existing_indices:
            next_index = max(existing_indices) + 1

        if not existing_indices and base_name in config_loadouts:
            next_index = 1

        presetId = f"{base_name}-{next_index}"

        if not existing_indices and base_name not in config_loadouts:
            presetId = f"{base_name}-1"

        creationTime = currentTime

        config_loadouts[presetId] = {
            "loadouts": loadouts,
            "displayName": displayName,
            "creationTime": creationTime,
            "updatedTime": currentTime
        }

        save_data_file(config_loadouts, accountId, "loadoutGroupPresets.json", file_exists)

        response = {
            "deploymentId": deploymentId,
            "accountId": accountId,
            "presetId": presetId,
            "athenaItemId": athenaItemId,
            "creationTime": creationTime,
            "updatedTime": currentTime,
            "loadouts": loadouts,
            "displayName": displayName,
            "presetFavoriteStatus": "EMPTY"
        }

        flow.response = http.Response.make(
            200,
            json.dumps(response),
            {"Content-Type": "application/json"}
        )
        return

    if ("/api/locker/v4/" in url and "/loadout-group-preset" in url) and method == "DELETE":
        try:
            presetId = flow.request.url.split("/")[11]
        except IndexError:
            return

        config_loadouts, file_exists = load_data_file(
            accountId,
            "loadoutGroupPresets.json",
            {}
        )

        if presetId in config_loadouts:
            del config_loadouts[presetId]
            save_data_file(config_loadouts, accountId, "loadoutGroupPresets.json", file_exists)

        self.profileRevision += 1
        currentRevision = self.profileRevision

        response = {
            "profileRevision": currentRevision,
            "profileId": "athena",
            "profileChangesBaseRevision": currentRevision,
            "profileCommandRevision": currentRevision,
            "profileChanges": [
                {
                    "changeType": "itemRemoved",
                    "itemId": presetId
                }
            ],
            "serverTime": currentTime
        }

        flow.response = http.Response.make(
            200,
            json.dumps(response),
            {"Content-Type": "application/json"}
        )
        return

    if "/api/locker/v4/" in url and url.endswith("/items") and method == "GET":
        athenaItemId = "Frosty"

        all_config = load_all_config(accountId, deploymentId, currentTime)
        activeLoadoutGroup_data = all_config["activeLoadoutGroup"]
        saved_loadouts = all_config["loadouts"]

        activeLoadoutGroup = {
            "deploymentId": activeLoadoutGroup_data.get("deploymentId", deploymentId),
            "accountId": activeLoadoutGroup_data.get("accountId", accountId),
            "athenaItemId": activeLoadoutGroup_data.get("athenaItemId", athenaItemId),
            "creationTime": activeLoadoutGroup_data.get("creationTime", currentTime),
            "updatedTime": activeLoadoutGroup_data.get("updatedTime", currentTime),
            "loadouts": activeLoadoutGroup_data.get("loadouts", {}),
            "shuffleType": activeLoadoutGroup_data.get("shuffleType", "DISABLED")
        }

        loadoutGroupPresets = []

        for presetId, data in saved_loadouts.items():
            loadoutGroupPresets.append({
                "deploymentId": deploymentId,
                "accountId": accountId,
                "presetId": presetId,
                "athenaItemId": athenaItemId,
                "creationTime": data.get("creationTime", currentTime),
                "updatedTime": data.get("updatedTime", currentTime),
                "loadouts": data.get("loadouts", {}),
                "displayName": data.get("displayName", "Saved Loadout"),
                "presetFavoriteStatus": "EMPTY"
            })

        response = {
            "activeLoadoutGroup": activeLoadoutGroup,
            "loadoutGroupPresets": loadoutGroupPresets
        }

        flow.response = http.Response.make(
            200,
            json.dumps(response),
            {"Content-Type": "application/json"}
        )
        return

    if "/QueryProfile?profileId=athena" in url and method == "POST":
        try:
            data = json.loads(flow.response.get_text())
            profileChanges = data.get("profileChanges", [])

            if profileChanges and len(profileChanges) > 0:
                profile = profileChanges[0].get("profile")

                if profile:
                    items = build_athena_profile_items(self, accountId, deploymentId, currentTime)
                    
                    if "stats" in profile and "attributes" in profile["stats"]:
                        profile["stats"]["attributes"]["level"] = self.athena_stats["attributes"].get("level", 999)
                        profile["stats"]["attributes"]["xp"] = self.athena_stats["attributes"].get("xp", 0)
                        profile["stats"]["attributes"]["past_seasons"] = self.athena_stats["attributes"].get("past_seasons", [])
                    
                    profile["items"] = items
                    profile["stats"] = self.athena_stats

                    flow.response.set_text(json.dumps(data))
        except Exception:
            pass
        return
    
    if "/ClientQuestLogin?profileId=athena" in url and method == "POST":
        try:
            data = json.loads(flow.response.get_text())
            
            self.profileRevision += 1
            currentRevision = self.profileRevision

            items = build_athena_profile_items(self, accountId, deploymentId, currentTime)
            
            profile = {
                "created": currentTime,
                "updated": currentTime,
                "rvn": currentRevision,
                "wipeNumber": 1,
                "accountId": accountId,
                "profileId": "athena",
                "version": "no_version",
                "items": items,
                "commandRevision": currentRevision,
                "profileCommandRevision": currentRevision,
                "profileChangesBaseRevision": currentRevision,
                "stats": self.athena_stats 
            }
            
            data["profileChanges"] = [
                {
                    "changeType": "fullProfileUpdate",
                    "profile": profile
                }
            ]
            
            data["profileRevision"] = currentRevision
            data["profileChangesBaseRevision"] = currentRevision
            data["profileCommandRevision"] = currentRevision
            
            flow.response.set_text(json.dumps(data))
        except Exception as e:
            print(f"Error in ClientQuestLogin: {e}")
            pass
        return


    if "/QueryProfile?profileId=common_core" in url and method == "POST":
        try:
            data = json.loads(flow.response.get_text())
            profileChanges = data.get("profileChanges", [])

            gift_status, _ = load_frosty_gift_status(accountId)
            hasGifted = gift_status.get("hasGifted", False)

            if profileChanges and len(profileChanges) > 0:
                profile = profileChanges[0].get("profile")

                if profile:
                    profile["items"] = {}

                    profile["items"]["Currency:MtxPurchased"] = {
                        "templateId": "Currency:MtxPurchased",
                        "attributes": {
                            "platform": "EpicPC"
                        },
                        "quantity": 1000000
                    }

                    if not hasGifted:
                        gift_itemId = "GiftBox:GB_Cyclone"
                        gift_data = {
                            "templateId": "GiftBox:GB_Cyclone",
                            "attributes": {
                                "fromAccountId": "Frosty",
                                "lootList": [
                                    {
                                        "itemProfile": "common_core",
                                        "itemGuid": "Currency:MtxPurchased",
                                        "itemType": "Currency:MtxPurchased",
                                        "quantity": 1000000
                                    }
                                ],
                                "level": 1,
                                "giftedOn": datetime.utcnow().isoformat() + "Z"
                            },
                            "quantity": 1
                        }

                        profile["items"][gift_itemId] = gift_data

                        profileChanges.append({
                            "changeType": "itemAdded",
                            "itemId": gift_itemId,
                            "item": gift_data
                        })

                    if hasattr(self, 'common_core_items') and self.common_core_items:
                        profile["items"].update(self.common_core_items)

                    flow.response.set_text(json.dumps(data))
        except Exception:
            pass
        return

    if "/SetItemFavoriteStatusBatch?profileId=athena" in url and method == "POST":
        text: str = str(flow.request.get_text())
        favData = json.loads(str(object=text))

        changeValue = favData["itemFavStatus"][0]
        itemIds: list[str] = favData["itemIds"]

        saved_status, file_exists = load_data_file(
            accountId,
            "savedStatus.json",
            {"favorite": [], "archived": []}
        )

        favoriteList = saved_status["favorite"]

        for itemId in itemIds:
            if changeValue:
                if itemId not in favoriteList:
                    favoriteList.append(itemId)
            else:
                if itemId in favoriteList:
                    favoriteList.remove(itemId)

            if itemId not in self.athena:
                self.athena[itemId] = {"attributes": {}}
            self.athena[itemId]["attributes"]["favorite"] = changeValue

        save_data_file(saved_status, accountId, "savedStatus.json", file_exists)

        if hasattr(self, 'athena_items') and self.athena_items:
            self.athena.update(self.athena_items)

        self.profileRevision += 1
        currentRevision = self.profileRevision

        response = {
            "profileRevision": currentRevision,
            "profileId": "athena",
            "profileChangesBaseRevision": currentRevision,
            "profileCommandRevision": currentRevision,
            "profileChanges": [
                {
                    "changeType": "fullProfileUpdate",
                    "profile": {
                        "created": datetime.utcnow().isoformat() + "Z",
                        "updated": datetime.utcnow().isoformat() + "Z",
                        "rvn": currentRevision,
                        "wipeNumber": 1,
                        "accountId": accountId,
                        "profileId": "athena",
                        "version": "no_version",
                        "items": self.athena,
                        "commandRevision": currentRevision,
                        "profileCommandRevision": currentRevision,
                        "profileChangesBaseRevision": currentRevision,
                        "stats": self.athena_stats
                    },
                }
            ],
        }

        flow.response = http.Response.make(
            200,
            json.dumps(response),
            {"Content-Type": "application/json"}
        )
        return

    if "/SetItemArchivedStatusBatch?profileId=athena" in url and method == "POST":
        text: str = str(flow.request.get_text())
        archiveData = json.loads(str(object=text))

        changeValue = archiveData["archived"]
        itemIds: list[str] = archiveData["itemIds"]

        saved_status, file_exists = load_data_file(
            accountId,
            "savedStatus.json",
            {"favorite": [], "archived": []}
        )

        archived_list = saved_status["archived"]

        for itemId in itemIds:
            if changeValue:
                if itemId not in archived_list:
                    archived_list.append(itemId)
            else:
                if itemId in archived_list:
                    archived_list.remove(itemId)

            if itemId not in self.athena:
                self.athena[itemId] = {"attributes": {}}
            self.athena[itemId]["attributes"]["archived"] = changeValue

        save_data_file(saved_status, accountId, "savedStatus.json", file_exists)

        if hasattr(self, 'athena_items') and self.athena_items:
            self.athena.update(self.athena_items)

        self.profileRevision += 1
        currentRevision = self.profileRevision

        response = {
            "profileRevision": currentRevision,
            "profileId": "athena",
            "profileChangesBaseRevision": currentRevision,
            "profileCommandRevision": currentRevision,
            "profileChanges": [
                {
                    "changeType": "fullProfileUpdate",
                    "profile": {
                        "created": datetime.utcnow().isoformat() + "Z",
                        "updated": datetime.utcnow().isoformat() + "Z",
                        "rvn": currentRevision,
                        "wipeNumber": 1,
                        "accountId": accountId,
                        "profileId": "athena",
                        "version": "no_version",
                        "items": self.athena,
                        "commandRevision": currentRevision,
                        "profileCommandRevision": currentRevision,
                        "profileChangesBaseRevision": currentRevision,
                        "stats": self.athena_stats
                    },
                }
            ],
        }

        flow.response = http.Response.make(
            200,
            json.dumps(response),
            {"Content-Type": "application/json"}
        )
        return