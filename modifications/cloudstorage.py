import json
from datetime import datetime
import hashlib

from mitmproxy import http

from handlers import filters

DefaultGame = r"""[/Script/FortniteGame.FortGlobals]
bAllowLogout=true
bIgnoreItemOwnership=true

[/Script/FortniteGame.FortOnlineAccount]
bEnableEulaCheck=false
bShouldCheckIfPlatformAllowed=false
bDisableInventoryValidation=true

[Core.Log.V2]
LogScheduledEvents=NoLogging
LogSparksSongCatalog=NoLogging
LogPrtm=NoLogging
LogIastreaming=NoLogging
LogFortCreativeDiscovery=NoLogging
LogQoservices=NoLogging
LogFortUIContainer=NoLogging
LogFortMemoryCache=NoLogging

[/Script/FortniteGame.FortTextHotfixConfig]
+TextReplacements=(Category=Game, bIsMinimalPatch=True, Namespace="MMRegion", Key="NA-East", NativeString="NA-East", LocalizedStrings=(("en","Frosty - (NA EAST)")))
+TextReplacements=(Category=Game, bIsMinimalPatch=True, Namespace="MMRegion", Key="NA-Central", NativeString="NA-Central", LocalizedStrings=(("en","Frosty - (NA CENTRAL)")))
+TextReplacements=(Category=Game, bIsMinimalPatch=True, Namespace="MMRegion", Key="Europe", NativeString="Europe", LocalizedStrings=(("en","Frosty - (EU)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="7F2290884F3C183ED89E8381EE6DA50B", NativeString="Renegade Raider", LocalizedStrings=(("en","Renegade Raider (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="F00008764855E78F843265A64A3A647C", NativeString="Rare renegade raider outfit.", LocalizedStrings=(("en","Xoid made Frosty! 🔥")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="094862454753438A26B064B5530BFBC7", NativeString="Skull Trooper ", LocalizedStrings=(("en","Skull Trooper (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="D58D2AD2489B9BB33BDEFA95E356FD16", NativeString="Victory runs bone-deep.", LocalizedStrings=(("en","Xoid made Frosty! 🔥")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="155B1696493173BD55BE58BFEC07045C", NativeString="PURPLE GLOW", LocalizedStrings=(("en","OG STYLE (PURPLE)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="CCEA96874DE4494D89B83C93270AD854", NativeString="Black & Gold", LocalizedStrings=(("en","OG STYLE (Black & Gold)"))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="CCE6221946302476836955AF573D3A1A", NativeString="Doombot Agent", LocalizedStrings=(("en","Doombot Agent (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="9A70822740F88A3C3332C18EAC122D86", NativeString="5 Ton Hammer", LocalizedStrings=(("en","BAN HAMMER (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="A24A10AA4DC34F3CFF7DD39388C66BA5", NativeString="Made from two very heavy frying pans.", LocalizedStrings=(("en","Ban All The Cheaters With One Smack!")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="B2B0BD0B4A3FCADAE2949F99FBBCEF96", NativeString="TBD", LocalizedStrings=(("en","Xoid made Frosty! 🔥")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="39CD0E7E4EC4F4826D0E0085BDFE8A8F", NativeString="TBD", LocalizedStrings=(("en","Epic Employee (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="7EB1654E4F69DD37F3C4DDBB51D2D9E4", NativeString="Ghoul Trooper", LocalizedStrings=(("en","Ghoul Trooper (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="28C906AE40C26558909D1691E97C8BFC", NativeString="Epic ghoul trooper outfit. ", LocalizedStrings=(("en","Xoid made Frosty! 🔥")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="8D23E14A431EAC5EB9B8AC823C9CD807", NativeString="Pink", LocalizedStrings=(("en","OG STYLE (PINK)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="C040CC7C48D54392B62576B795CCB905", NativeString="Aerial Assault Trooper", LocalizedStrings=(("en","Aerial Assault Trooper (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="8165914748D01D4FFCC8EDAB9AD8B819", NativeString="Rare aerial assault trooper outfit.", LocalizedStrings=(("en","Xoid made Frosty! 🔥")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="8A28506D4E56895C0A8AB8B6C14801FF", NativeString="Black & Gold", LocalizedStrings=(("en","OG STYLE (BLACK & GOLD)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="7D549B044F3E7DA13BC8DEB1B22221C2", NativeString="Doombot Agent", LocalizedStrings=(("en","Doombot Agent (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="F60E566D43D65CD4465D0286CD799959", NativeString="Set_01_OA", LocalizedStrings=(("en","Set_01_OA (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="2A41CF844B7DA5C23DBF79BD0E802B30", NativeString="Set_01_OA_SG", LocalizedStrings=(("en","Set_01_OA_SG (Frosty)")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="4B2030824748140B6D92FC966363E7DF", NativeString="PLAY", LocalizedStrings=(("en","Frosty")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="81A71B7E404E504318942C9C41FFECF2", NativeString="PLAY", LocalizedStrings=(("en","Frosty")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="85FC8D7143C25ADFBEF63CB1FC975866", NativeString="PLAY", LocalizedStrings=(("en","Frosty")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="B671920848A6A405C36209AE3B504354", NativeString="PLAY", LocalizedStrings=(("en","Frosty")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="E0DD02F84847DD2AB7803AB9F70BA825", NativeString="PLAY", LocalizedStrings=(("en","Frosty")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="F6FDE358474B04C11BE555A64654917D", NativeString="PLAY", LocalizedStrings=(("en","Frosty")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="1F616712450B9982017E3A94E0ACF2B9", NativeString="Play", LocalizedStrings=(("en","Frosty")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="6A4321D94713E74B8F5C35B410D39F06", NativeString="Play", LocalizedStrings=(("en","Frosty")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="A24A2EF64B70460E1F1BA08365CF28AC", NativeString="Aim Assist", LocalizedStrings=(("en","Aimbot")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="B1548DE94CE82BD9F92942BABFC16479", NativeString="Aim Assist Strength", LocalizedStrings=(("en","Aimbot Smoothness")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="3E739C1949D4F2B8906FD2974B4245A0", NativeString="Allow Aim Assist", LocalizedStrings=(("en","Allow Aimbot")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="68F871BF4F01E3572057E7AE91970ECB", NativeString="Allow gamepad aim assist in game", LocalizedStrings=(("en","Allow aimbot to work with controllers!")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="D37FEB774C75D7318E2C15B1DD806A88", NativeString="How much aim assist to apply.", LocalizedStrings=(("en","How smooth the aimbot locks onto enemies")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="8CCE3CE1419F05AA386373956C525FD2", NativeString="Turns aim assist on/off. When on, this helps attract your aim towards enemy players when using a controller.", LocalizedStrings=(("en","Turns aimbot on/off. When on, this automatically puts your crosshair on nearby enemies.")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="454BB5B74B7D9C7AC879998D7E4280F7", NativeString="LOCKER", LocalizedStrings=(("en","Frosty Cosmetics")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="43409AAD4ACF37738671F88A006A8008", NativeString="Locker", LocalizedStrings=(("en","Frosty Cosmetics")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="FED6D7F240BB6695BE1891A78505279C", NativeString="Pump Shotgun", LocalizedStrings=(("en","Xoid's 200 Pump")))
+TextReplacements=(Category=Game, Namespace="", bIsMinimalPatch=True, Key="D421D9CF4317671849D956BDA2BE052E", NativeString="Pump Shotgun", LocalizedStrings=(("en","Xoid's 200 Pump")))

[/Script/FortniteGame.FortLinksMatchmakingConfig]
!LinkTypeMatchmakingServicePercentChance=ClearArray
+LinkTypeMatchmakingServicePercentChance=(LinkType="valkyrie:application", PercentChance=1.0, MatchmakingService="Epic")
+LinkTypeMatchmakingServicePercentChance=(LinkType="Creative:Island", PercentChance=1.0, MatchmakingService="Epic")
!PublicUGCLinkTypeMatchmakingServicePercentChance=ClearArray
+PublicUGCLinkTypeMatchmakingServicePercentChance=(LinkType="valkyrie:application", PercentChance=1.0, MatchmakingService="Epic")
+PublicUGCLinkTypeMatchmakingServicePercentChance=(LinkType="Creative:Island", PercentChance=1.0, MatchmakingService="Epic")


[/Script/FortniteGame.FortPawn]
EmoteToFireCooldownTime=0
bAllowUnlockedItems=true
"""

DefaultEngine = r"""[Core.Log]
LogEngine=All
LogNetDormancy=All
LogNetPartialBunch=All
OodleHandlerComponentLog=All
LogSpectatorBeacon=All
LogHttp=All
LogProfileSys=All
LogOnlineAccount=All
LogOnline=All
LogOnlineInteractions=All
LogAnalytics=All
PacketHandlerLog=All
LogPartyBeacon=All
LogNet=All
LogBeacon=All
LogNetTraffic=All
LogEOSSDK=All
LogXmpp=All
LogParty=All
LogHotfixManager=All
LogMatchmakingServiceClient=All
LogScriptCore=All
LogSkinnedMeshComp=All
LogFortAbility=All
LogContentBeacon=All
LogEasyAntiCheatServer=All
LogEasyAntiCheatClient=All
LogBattlEye=All

[ConsoleVariables]
"""


DefaultRuntimeOptions = r""""""

def compute_hashes(data: str):
    encoded = data.encode("utf-8")
    return hashlib.sha1(encoded).hexdigest(), hashlib.sha256(encoded).hexdigest()

@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    url = flow.request.pretty_url
    method = flow.request.method

    sha1_game, sha256_game = compute_hashes(DefaultGame)
    sha1_engine, sha256_engine = compute_hashes(DefaultEngine)
    sha1_runtime, sha256_runtime = compute_hashes(DefaultRuntimeOptions)

    if url.endswith("/fortnite/api/cloudstorage/system") and method == "GET":
        metadata = [
            {
                "uniqueFilename": "DefaultGame.ini",
                "filename": "DefaultGame.ini",
                "hash": sha1_game,
                "hash256": sha256_game,
                "length": len(DefaultGame.encode("utf-8")),
                "contentType": "text/plain",
                "uploaded": datetime.utcnow().isoformat() + "Z",
                "storageType": "S3",
                "doNotCache": True
            },
            {
                "uniqueFilename": "DefaultEngine.ini",
                "filename": "DefaultEngine.ini",
                "hash": sha1_engine,
                "hash256": sha256_engine,
                "length": len(DefaultEngine.encode("utf-8")),
                "contentType": "text/plain",
                "uploaded": datetime.utcnow().isoformat() + "Z",
                "storageType": "S3",
                "doNotCache": True
            },
            {
                "uniqueFilename": "DefaultRuntimeOptions.ini",
                "filename": "DefaultRuntimeOptions.ini",
                "hash": sha1_runtime,
                "hash256": sha256_runtime,
                "length": len(DefaultRuntimeOptions.encode("utf-8")),
                "contentType": "text/plain",
                "uploaded": datetime.utcnow().isoformat() + "Z",
                "storageType": "S3",
                "doNotCache": True
            }
        ]

        flow.response = http.Response.make(
            200,
            json.dumps(metadata),
            {"Content-Type": "application/json"}
        )

    if url.endswith("/fortnite/api/cloudstorage/system/config") and method == "GET":
        response = {
            "lastUpdated": datetime.utcnow().isoformat() + "Z",
            "disableV2": False,
            "isAuthenticated": False,
            "enumerateFilesPath": "/api/cloudstorage/system",
            "enableMigration": False,
            "enableWrites": False,
            "epicAppName": "Live",
            "transports": {
                "McpProxyTransport": {
                    "name": "McpProxyTransport",
                    "type": "ProxyStreamingFile",
                    "appName": "fortnite",
                    "isEnabled": True,
                    "isRequired": True,
                    "isPrimary": True,
                    "timeoutSeconds": 30,
                    "priority": 10
                },
                "McpSignatoryTransport": {
                    "name": "McpSignatoryTransport",
                    "type": "ProxySignatory",
                    "appName": "fortnite",
                    "isEnabled": False,
                    "isRequired": False,
                    "isPrimary": False,
                    "timeoutSeconds": 30,
                    "priority": 20
                },
                "DssDirectTransport": {
                    "name": "DssDirectTransport",
                    "type": "DirectDss",
                    "appName": "fortnite",
                    "isEnabled": True,
                    "isRequired": False,
                    "isPrimary": False,
                    "timeoutSeconds": 30,
                    "priority": 30
                }
            }
        }

        flow.response = http.Response.make(
            200,
            json.dumps(response),
            {"Content-Type": "application/json"}
        )
    
    if url.endswith("/fortnite/api/cloudstorage/system/DefaultGame.ini") and method == "GET":
        flow.response = http.Response.make(
            200,
            DefaultGame.encode("utf-8"),
            {"Content-Type": "text/plain"}
        )

    if url.endswith("/fortnite/api/cloudstorage/system/DefaultEngine.ini") and method == "GET":
        flow.response = http.Response.make(
            200,
            DefaultEngine.encode("utf-8"),
            {"Content-Type": "text/plain"}
        )

    if url.endswith("/fortnite/api/cloudstorage/system/DefaultRuntimeOptions.ini") and method == "GET":
        flow.response = http.Response.make(
            200,
            DefaultRuntimeOptions.encode("utf-8"),
            {"Content-Type": "text/plain"}
        )