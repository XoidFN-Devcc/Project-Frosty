import json

from mitmproxy import http, ctx
import xml.etree.ElementTree as ET

from handlers import filters

accountId = ""
jabberId = ""
xmppFlow = None
xmppReady = False


def _create_presence_message(friend_account_id: str, statusData: dict):
    global accountId, jabberId

    friend_account_id = str(friend_account_id or '').strip()
    if not friend_account_id or not accountId or not jabberId:
        return None

    message = ET.Element(
        "presence",
        {
            "xmlns": "jabber:client",
            "from": f"{friend_account_id}@prod.ol.epicgames.com/V2:Fortnite:WIN::{friend_account_id}",
            "to": f"{accountId}@prod.ol.epicgames.com/{jabberId}",
        }
    )
    dataElement = ET.SubElement(message, "status")
    dataElement.text = json.dumps(statusData)
    return ET.tostring(message)


def _inject_xmpp_message(message: bytes) -> bool:
    global xmppFlow
    if not xmppFlow:
        return False
    try:
        ctx.master.commands.call("inject.websocket", xmppFlow, True, message)
        return True
    except Exception:
        return False


def _inject_presence(statusData: dict) -> bool:
    return False


def update_xmpp_init():
    data = {
        "Status": "",
        "bIsPlaying": False,
        "bIsJoinable": False,
        "bHasVoiceSupport": False,
        "SessionId": "",
        "ProductName": "Fortnite",
        "Properties": {}
    }

    return _inject_presence(data)


@filters.is_fortnite_agent
def response(self, flow: http.HTTPFlow):
    global accountId, jabberId, xmppFlow, xmppReady

    url = flow.request.pretty_url
    method = flow.request.method

    if url.endswith("/account/api/oauth/token") and method == "POST":
        try:
            data = json.loads(flow.response.get_text())
            if "in_app_id" in data:
                accountId = data["in_app_id"]
                if jabberId and xmppFlow:
                    update_xmpp_init()
        except Exception:
            return


def websocket_message(self, flow: http.HTTPFlow):
    global jabberId, xmppFlow, xmppReady

    url = flow.request.pretty_url

    if not flow.websocket or not flow.websocket.messages:
        return

    if "//xmpp-service-prod.ol.epicgames.com/" not in url:
        return

    if xmppFlow is not flow:
        jabberId = ""
        xmppReady = False
    xmppFlow = flow

    messages = flow.websocket.messages
    if not messages:
        return

    msg = messages[-1]
    clientMsg = msg.from_client

    if isinstance(msg.content, bytes):
        msg_str = msg.content.decode('utf-8', errors='ignore')
    else:
        msg_str = str(msg)

    if not clientMsg and not xmppReady and "jabberId" in msg_str:
        try:
            msg_data = json.loads(msg_str)
            if isinstance(msg_data, dict) and "jabberId" in msg_data:
                jabberId = msg_data["jabberId"]
                xmppReady = True
                if accountId and xmppFlow:
                    update_xmpp_init()
        except Exception:
            pass
