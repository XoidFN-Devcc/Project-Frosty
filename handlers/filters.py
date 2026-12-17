from mitmproxy import http

def is_fortnite_agent(func):
    """Decorator to filter requests to Fortnite endpoints only"""
    def wrapper(self, flow: http.HTTPFlow):
        user_agent = flow.request.headers.get("User-Agent", "")
        url_lower = flow.request.pretty_url.lower()

        # Enhanced Fortnite detection
        fortnite_indicators = [
            "Fortnite" in user_agent,
            "EpicGamesLauncher" in user_agent,
            "FortniteClient" in user_agent,
            "epicgames" in url_lower,
            "fortnite" in url_lower,
            "epicgames.com" in url_lower,
            "cloudstorage" in url_lower,
            "api.cloudstorage" in url_lower
        ]

        if any(fortnite_indicators):
            return func(self, flow)
        else:
            return
    return wrapper

def is_cloudstorage(func):
    """Decorator to filter cloudstorage endpoints"""
    def wrapper(self, flow: http.HTTPFlow):
        if "/cloudstorage/" in flow.request.pretty_url:
            return func(self, flow)
    return wrapper

def is_mcp(func):
    """Decorator to filter MCP endpoints"""
    def wrapper(self, flow: http.HTTPFlow):
        if "/mcp/" in flow.request.pretty_url or "/MCP/" in flow.request.pretty_url:
            return func(self, flow)
    return wrapper

def is_xmpp(func):
    """Decorator to filter XMPP endpoints"""
    def wrapper(self, flow: http.HTTPFlow):
        if "xmpp" in flow.request.pretty_url.lower() or "jabber" in flow.request.pretty_url.lower():
            return func(self, flow)
    return wrapper

def clean_loadout_items(loadouts):
    """Clean and validate loadout items to prevent invalid items"""
    cleaned_loadouts = {}

    if not isinstance(loadouts, dict):
        return cleaned_loadouts

    for schema_name, loadout_data in loadouts.items():
        if not isinstance(loadout_data, dict):
            continue

        cleaned_loadout = {
            "loadoutSlots": [],
            "version": loadout_data.get("version", 1)
        }

        loadout_slots = loadout_data.get("loadoutSlots", [])
        for slot in loadout_slots:
            if not isinstance(slot, dict):
                continue

            slot_template = slot.get("slotTemplate", "")
            equipped_item = slot.get("equippedItemId", "")
            if equipped_item and isinstance(equipped_item, str):
                parts = equipped_item.split(":")
                if len(parts) > 2:
                    equipped_item = f"{parts[0]}:{parts[1]}"

            # Only allow known slot templates and valid item IDs
            if (slot_template and equipped_item and
                len(equipped_item) > 0 and len(equipped_item) < 100):
                cleaned_slot = {
                    "slotTemplate": slot_template,
                    "equippedItemId": equipped_item,
                    "itemCustomizations": slot.get("itemCustomizations", [])
                }
                cleaned_loadout["loadoutSlots"].append(cleaned_slot)

        # Only keep loadouts with valid slots
        if cleaned_loadout["loadoutSlots"]:
            cleaned_loadouts[schema_name] = cleaned_loadout

    return cleaned_loadouts
