import json

SHARED_STATE = {}

languages = {
    "ar": ("Project Frosty", "أهلاً بك في Xtar!\nصُنع بواسطة Xoid\n"),
    "en": ("Project Frosty", "Made by Xoid\n"),
    "de": ("Project Frosty", "Erstellt von Xoid\n"),
    "es": ("Project Frosty", "Hecho por Xoid\n"),
    "es-419": ("Project Frosty", "Hecho por Xoid\n"),
    "fr": ("Project Frosty", "Créé par Xoid\n"),
    "id": ("Project Frosty", "Dibuat oleh Xoid\n"),
    "it": ("Project Frosty", "Realizzato da Xoid\n"),
    "ja": ("Project Frosty", "作成者：Xoid\n"),
    "ko": ("Project Frosty", "제작자: Xoid\n"),
    "pl": ("Project Frosty", "Stworzone przez Xoid\n"),
    "pt-BR": ("Project Frosty", "Feito por Xoid\n"),
    "ru": ("Project Frosty", "Сделано Xoid\n"),
    "th": ("Project Frosty", "สร้างโดย Xoid\n"),
    "tr": ("Project Frosty", "Xoid tarafından yapıldı\n"),
    "vi": ("Project Frosty", "Được tạo bởi Xoid\n"),
    "zh-CN": ("Project Frosty", "由 Xoid 制作\n"),
    "zh-Hant": ("Project Frosty", "由 Xoid 製作\n"),
}

def set_locale_from_flow(flow):
    url = flow.request.pretty_url
    method = flow.request.method
    
    if url.endswith("/content/api/pages/fortnite-game/") and method == "GET":
        try:
            data = json.loads(flow.response.get_text())
            locale = data.get('_locale', 'en-US')
            SHARED_STATE['fortnite_game_locale'] = locale
        except (json.JSONDecodeError, AttributeError):
            pass

def get_localized_text(locale=None):
    fortnite_game_locale = SHARED_STATE.get('fortnite_game_locale')
    effective_locale = fortnite_game_locale or locale or "en"
    
    title, body = languages.get("en")
    
    if effective_locale in languages:
        title, body = languages[effective_locale]
        return title, body
        
    lang_prefix = effective_locale.split('-')[0]
    if lang_prefix in languages:
        title, body = languages[lang_prefix]
        return title, body

    for lang_prefix, (t, b) in languages.items():
        if effective_locale.startswith(lang_prefix):
            title = t
            body = b
            break
            
    return title, body