"""Rooms and places: full backdrops built from the prop library. ROOMS[name] = definition; draw(pen, name, backdrop_dict)."""
import math
import difflib
from toolbox_engine import prop, INK

FL = 0.78  # floor line (fraction of height)


def G(name, x, rf):  # prop standing on the floor
    return (name, x, FL + 0.01 - 0.9 * rf, rf)


def W(name, x, y, rf):  # prop hung on the wall / floating
    return (name, x, y, rf)


# kind: in (indoor) | out (outdoor) | space | water ;  wall/top = wall or sky colour, floor/bottom = floor or ground colour
ROOMS = {
    # ---- work ----
    "office": dict(kind="in", wall=(220, 228, 238), floor=(150, 130, 110), items=[W("window", .2, .3, .17), W("whiteboard", .75, .3, .17), G("plant_pot", .92, .1), G("filing_cabinet", .08, .12), W("calendar_page", .5, .22, .07)]),
    "open_office": dict(kind="in", wall=(226, 232, 240), floor=(120, 130, 150), items=[W("window", .15, .3, .15), W("window", .85, .3, .15), G("desktop_pc", .3, .1), G("desktop_pc", .7, .1), G("office_chair", .5, .1), G("plant_pot", .93, .1)]),
    "meeting_room": dict(kind="in", wall=(228, 224, 214), floor=(110, 100, 96), items=[W("presentation_screen", .5, .3, .2), G("table_round", .2, .12), G("office_chair", .8, .1), W("clock_wall", .88, .12, .05) if False else W("stopwatch", .9, .12, .05)]),
    "startup_garage": dict(kind="in", wall=(170, 160, 150), floor=(100, 96, 92), items=[W("window", .25, .3, .14), G("laptop", .3, .07), G("desktop_pc", .6, .1), G("trash_can", .9, .1), W("whiteboard", .75, .28, .15), W("lightbulb_idea", .5, .15, .06)]),
    "server_room": dict(kind="in", wall=(26, 34, 56), floor=(40, 50, 76), items=[G("server_rack", .12, .2), G("server_rack", .32, .2), G("server_rack", .52, .2), G("server_rack", .72, .2), G("server_rack", .9, .2)]),
    "data_center_hall": dict(kind="in", wall=(18, 24, 44), floor=(34, 44, 70), items=[G("server_rack", .1, .24), G("server_rack", .3, .24), G("server_rack", .7, .24), G("server_rack", .9, .24), W("wifi", .5, .2, .08)]),
    "hacker_den": dict(kind="in", wall=(12, 14, 24), floor=(26, 28, 40), items=[W("binary", .2, .25, .13), W("binary", .8, .25, .13), G("desktop_pc", .5, .14), G("keyboard", .5, .05), W("bug", .5, .14, .07)]),
    "lab": dict(kind="in", wall=(228, 240, 244), floor=(190, 200, 210), items=[G("microscope", .2, .13), G("flask", .5, .1), W("dna", .8, .3, .13), G("atom", .85, .09) if False else G("telescope", .88, .13), W("thermometer", .08, .3, .09)]),
    "hospital_room": dict(kind="in", wall=(226, 240, 240), floor=(190, 205, 205), items=[G("bed", .3, .17), W("heart_pulse", .75, .3, .1), G("stethoscope", .8, .08) if False else G("first_aid", .9, .09), W("window", .6, .3, .12)]),
    "classroom": dict(kind="in", wall=(238, 232, 210), floor=(170, 140, 100), items=[W("blackboard", .5, .3, .22), G("backpack", .12, .08), G("books_stack", .88, .08), W("globe_stand", .12, .3, .09), W("clock", .88, .15, .06) if False else W("stopwatch", .88, .14, .05)]),
    "courtroom": dict(kind="in", wall=(150, 112, 80), floor=(96, 66, 46), items=[G("podium", .5, .2), W("flag_pole", .1, .4, .2), W("flag_pole", .9, .4, .2), W("scale_balance", .5, .22, .1), G("gavel", .5, .06) if False else W("gavel", .5, .42, .05)]),
    "newsroom": dict(kind="in", wall=(40, 50, 80), floor=(60, 66, 90), items=[W("tv", .2, .3, .14), W("tv", .5, .3, .14), W("tv", .8, .3, .14), G("microphone", .5, .12), W("newspaper", .5, .12, .06) if False else W("siren", .92, .12, .06)]),
    "tv_studio": dict(kind="in", wall=(60, 40, 100), floor=(40, 36, 60), items=[W("tv", .5, .3, .18), G("video_camera", .15, .12), G("microphone", .85, .12), W("lightbulb_idea", .2, .12, .05)]),
    "press_conference": dict(kind="in", wall=(40, 60, 110), floor=(56, 56, 76), items=[G("podium", .5, .2), W("flag_pole", .12, .4, .18), W("flag_pole", .88, .4, .18), G("microphone", .5, .22) if False else G("camera", .15, .09), G("camera", .85, .09)]),
    "capitol_hall": dict(kind="in", wall=(236, 230, 216), floor=(150, 140, 130), items=[W("capitol", .5, .32, .22), G("podium", .15, .14), W("flag_pole", .88, .4, .18), G("ballot_box", .85, .09)]),
    "trading_floor": dict(kind="in", wall=(16, 26, 44), floor=(30, 40, 62), items=[W("stock_ticker", .5, .15, .12), W("chart_up", .2, .35, .13), W("chart_down", .8, .35, .13), G("desktop_pc", .3, .1), G("desktop_pc", .7, .1)]),
    "bank_lobby": dict(kind="in", wall=(236, 228, 206), floor=(170, 160, 140), items=[W("bank", .5, .32, .2), G("atm", .12, .15), G("safe_vault", .88, .14), G("plant_pot", .3, .09)]),
    "cafe": dict(kind="in", wall=(206, 170, 130), floor=(110, 80, 60), items=[W("window", .2, .3, .14), G("table_round", .5, .13), G("coffee_cup", .5, .05), G("plant_pot", .9, .12), W("coffee_bean", .8, .25, .06)]),
    "store_interior": dict(kind="in", wall=(236, 238, 244), floor=(200, 196, 190), items=[G("bookshelf", .15, .17), G("shopping_cart", .5, .1), G("shopping_basket", .75, .06), W("price_tag", .85, .25, .07)]),
    "warehouse_floor": dict(kind="in", wall=(120, 130, 146), floor=(90, 94, 104), items=[G("package", .15, .1), G("package", .3, .13), G("forklift", .65, .15), G("package", .9, .1)]),
    "factory_floor": dict(kind="in", wall=(150, 150, 140), floor=(84, 84, 90), items=[G("robot_arm", .25, .2), G("robot_arm", .6, .2), W("siren", .9, .15, .06), G("package", .85, .09)]),
    # ---- home ----
    "living_room": dict(kind="in", wall=(236, 214, 190), floor=(140, 108, 80), items=[G("sofa", .3, .17), W("tv", .75, .3, .14), G("lamp_floor", .08, .17), G("plant_pot", .92, .13), W("window", .5, .3, .12)]),
    "bedroom": dict(kind="in", wall=(196, 206, 236), floor=(140, 110, 90), items=[G("bed", .35, .2), W("window", .8, .3, .13), G("lamp_floor", .1, .15), W("moon", .8, .2, .05) if False else W("mirror", .6, .32, .12)]),
    "kitchen": dict(kind="in", wall=(240, 232, 200), floor=(180, 160, 130), items=[G("fridge", .1, .2), G("stove", .35, .13), G("toaster", .6, .05), W("window", .75, .3, .13), G("washing_machine", .92, .14)]),
    "home_office": dict(kind="in", wall=(206, 220, 214), floor=(150, 120, 90), items=[G("desktop_pc", .4, .12), G("office_chair", .65, .12), G("bookshelf", .12, .2), W("window", .85, .3, .12), G("coffee_cup", .2, .05)]),
    "kids_room": dict(kind="in", wall=(255, 232, 190), floor=(170, 140, 110), items=[G("bed", .25, .15), G("backpack", .6, .1), G("books_stack", .8, .07), W("rainbow", .5, .25, .1), W("star", .85, .2, .05)]),
    "garage": dict(kind="in", wall=(150, 154, 160), floor=(100, 100, 106), items=[G("car", .35, .2), G("bicycle", .8, .14), W("window", .75, .28, .1)]),
    "gym": dict(kind="in", wall=(60, 66, 90), floor=(48, 50, 62), items=[W("trophy", .2, .3, .1), G("stopwatch", .8, .06) if False else W("stopwatch", .8, .3, .08), G("heart_pulse", .5, .08) if False else W("heart_pulse", .5, .25, .1)]),
    "library": dict(kind="in", wall=(170, 130, 96), floor=(110, 80, 60), items=[G("bookshelf", .12, .24), G("bookshelf", .35, .24), G("bookshelf", .6, .24), G("bookshelf", .85, .24), G("books_stack", .5, .07)]),
    "hotel_lobby": dict(kind="in", wall=(236, 220, 190), floor=(150, 120, 100), items=[G("sofa", .3, .13), G("plant_pot", .08, .14), G("podium", .75, .14), W("window", .5, .3, .13), W("key", .85, .25, .06)]),
    # ---- places ----
    "airport_gate": dict(kind="in", wall=(206, 220, 236), floor=(150, 160, 176), items=[W("window", .3, .3, .2), W("airplane", .3, .3, .1), G("shopping_cart", .75, .08) if False else G("backpack", .75, .08), W("clock", .8, .15, .05) if False else W("calendar_page", .85, .15, .06)]),
    "subway_platform": dict(kind="in", wall=(110, 120, 130), floor=(70, 72, 80), items=[G("train", .4, .2), W("bus_stop", .85, .5, .1) if False else G("street_light", .88, .15), W("traffic_light", .1, .4, .1)]),
    "street_day": dict(kind="out", top=(130, 196, 250), bottom=(220, 238, 252), floor=(76, 80, 94), items=[W("office_tower", .15, .5, .28), W("tall_skyscraper", .4, .45, .3), W("hotel", .75, .52, .24), G("car", .55, .08), G("street_light", .92, .2)]),
    "street_night": dict(kind="out", top=(14, 18, 44), bottom=(70, 70, 120), floor=(36, 40, 54), items=[W("office_tower", .15, .5, .28), W("tall_skyscraper", .45, .45, .3), W("moon", .85, .15, .06), G("taxi", .6, .09), G("street_light", .92, .2)]),
    "suburb": dict(kind="out", top=(140, 200, 250), bottom=(230, 244, 255), floor=(112, 184, 112), items=[G("house", .2, .2), G("house", .6, .17), G("tree", .85, .17), G("car", .4, .07)]),
    "park": dict(kind="out", top=(130, 200, 250), bottom=(226, 242, 255), floor=(104, 180, 100), items=[G("tree", .15, .24), G("tree", .8, .26), G("bicycle", .5, .1), W("cloud", .3, .15, .1), W("sun", .85, .12, .07)]),
    "beach": dict(kind="out", top=(120, 200, 250), bottom=(220, 244, 255), floor=(240, 220, 160), items=[G("palm_tree", .15, .25), G("sailboat", .6, .1) if False else W("sailboat", .6, .62, .1), W("sun", .8, .15, .08), W("wave", .5, .7, .08), G("tent", .85, .1)]),
    "mountain_view": dict(kind="out", top=(140, 196, 244), bottom=(236, 244, 255), floor=(96, 150, 96), items=[W("mountain", .3, .55, .3), W("mountain", .75, .58, .24), W("cloud", .5, .15, .1), W("sun", .12, .14, .07), G("pine_tree", .1, .18), G("pine_tree", .9, .2)]),
    "forest": dict(kind="out", top=(150, 210, 200), bottom=(220, 240, 220), floor=(70, 130, 80), items=[G("pine_tree", .12, .3), G("pine_tree", .35, .26), G("tree", .6, .28), G("pine_tree", .88, .3), W("sun", .5, .12, .06)]),
    "desert": dict(kind="out", top=(250, 210, 140), bottom=(255, 240, 200), floor=(232, 196, 130), items=[G("cactus", .2, .2), G("cactus", .75, .15), W("sun", .5, .15, .1)]),
    "farm": dict(kind="out", top=(140, 200, 250), bottom=(236, 246, 255), floor=(150, 190, 90), items=[G("barn", .25, .22), G("tractor", .7, .12), W("cloud", .5, .13, .08), W("sun", .88, .1, .06)]),
    "city_skyline": dict(kind="out", top=(100, 150, 230), bottom=(250, 220, 180), floor=(60, 66, 82), items=[W("tall_skyscraper", .12, .45, .3), W("office_tower", .32, .5, .26), W("tall_skyscraper", .58, .42, .34), W("hotel", .82, .54, .22), W("sun", .5, .2, .08)]),
    "stadium_field": dict(kind="out", top=(60, 100, 170), bottom=(150, 180, 220), floor=(70, 160, 90), items=[W("stadium", .5, .62, .22), W("star", .2, .18, .05), W("star", .8, .2, .04)]),
    "construction_site": dict(kind="out", top=(140, 200, 250), bottom=(230, 244, 255), floor=(190, 160, 120), items=[W("office_tower", .75, .45, .28), G("forklift", .25, .13), G("truck", .5, .1), G("package", .9, .08)]),
    "launch_pad": dict(kind="out", top=(60, 100, 190), bottom=(250, 200, 160), floor=(120, 126, 136), items=[G("rocket", .5, .38), W("cloud", .2, .2, .1), W("cloud", .8, .25, .08)]),
    "oil_field": dict(kind="out", top=(244, 190, 120), bottom=(255, 230, 190), floor=(150, 110, 70), items=[G("oil_rig", .3, .26), G("oil_rig", .7, .2), W("sun", .85, .12, .08)]),
    "solar_farm": dict(kind="out", top=(130, 200, 250), bottom=(236, 246, 255), floor=(150, 190, 100), items=[G("solar_panel", .2, .15), G("solar_panel", .5, .15), G("solar_panel", .8, .15), W("wind_turbine", .35, .45, .22), W("sun", .9, .1, .07)]),
    "space": dict(kind="space", top=(6, 8, 24), bottom=(24, 20, 60), items=[W("earth", .72, .3, .14), W("satellite", .25, .3, .08), W("star", .5, .12, .03), W("star", .15, .15, .025), W("rocket", .35, .6, .1)]),
    "moon_surface": dict(kind="space", top=(6, 8, 24), bottom=(20, 20, 40), ground=(180, 180, 188), items=[W("earth", .8, .25, .1), W("space_shuttle", .3, .5, .1), W("star", .5, .1, .03)]),
    "underwater": dict(kind="water", top=(60, 170, 230), bottom=(10, 60, 120), items=[W("fish", .25, .4, .08), W("fish", .7, .55, .1), W("sailboat", .5, .1, .06) if False else W("turtle", .5, .75, .1)]),
    "stage_conference": dict(kind="in", wall=(30, 30, 60), floor=(50, 44, 70), items=[G("podium", .5, .2), W("presentation_screen", .5, .3, .2), W("spark", .15, .2, .05), W("spark", .85, .22, .05)]),
    "concert": dict(kind="in", wall=(40, 20, 70), floor=(60, 40, 90), items=[G("guitar", .25, .15), G("speaker", .08, .18), G("speaker", .92, .18), G("microphone", .6, .18), W("music_note", .5, .25, .07)]),
    "movie_set": dict(kind="in", wall=(46, 46, 60), floor=(34, 34, 44), items=[G("video_camera", .3, .15), W("film_clapper", .7, .3, .1), W("lightbulb_idea", .5, .15, .06), G("popcorn", .88, .08)]),
    "classroom_tech": dict(kind="in", wall=(226, 236, 246), floor=(160, 150, 130), items=[W("blackboard", .5, .3, .2), G("laptop", .2, .06), G("laptop", .8, .06), W("robot_head", .85, .15, .07)]),
    "border_checkpoint": dict(kind="out", top=(130, 190, 240), bottom=(230, 244, 255), floor=(120, 120, 126), items=[W("flag_pole", .15, .45, .2), W("flag_pole", .85, .45, .2), G("road_sign", .5, .15), G("police_car", .5, .08) if False else G("truck", .5, .09)]),
    # ---- added: news-driven places ----
    "war_zone": dict(kind="out", top=(120, 110, 105), bottom=(96, 88, 76), floor=(86, 78, 66), items=[G("tank", .25, .12), G("soldier_helmet", .75, .08), W("missile", .6, .3, .09), W("siren", .9, .22, .05)]),
    "shipping_port": dict(kind="out", top=(150, 190, 225), bottom=(90, 110, 130), floor=(110, 120, 135), items=[G("container_ship", .4, .2), G("forklift", .85, .1), W("tariff_tag", .8, .3, .07)]),
    "senate_floor": dict(kind="in", wall=(226, 220, 205), floor=(120, 90, 70), items=[W("capitol", .5, .3, .18), G("senate_podium", .5, .16), W("flag_pole", .1, .4, .18), W("flag_pole", .9, .4, .18), G("ballot_vote", .85, .08)]),
    "stock_exchange_india": dict(kind="in", wall=(20, 30, 52), floor=(36, 46, 70), items=[W("stock_ticker", .5, .14, .12), W("sensex_bull", .2, .33, .12), W("nifty_bear", .8, .33, .12), G("ipo_bell", .5, .1)]),
    "village_india": dict(kind="out", top=(255, 214, 160), bottom=(190, 150, 90), floor=(180, 140, 85), items=[G("house", .25, .12), G("tree", .8, .12), G("wheat_crop", .55, .08), W("monsoon_cloud", .5, .3, .1)]),
    "street_market_india": dict(kind="out", top=(255, 205, 150), bottom=(160, 130, 100), floor=(150, 125, 95), items=[G("kirana_shop", .3, .15), G("auto_rickshaw", .75, .1), W("upi_phone", .6, .35, .07)]),
    "dental_clinic": dict(kind="in", wall=(215, 238, 238), floor=(160, 180, 180), items=[G("dental_chair", .5, .14), W("tooth", .15, .3, .08), W("x_ray", .85, .3, .09)]),
    "gym_fitness": dict(kind="in", wall=(60, 60, 80), floor=(40, 40, 52), items=[G("dumbbell", .25, .08), W("clock_wall", .8, .3, .08), G("yoga_pose", .72, .12)]),
    "sports_arena": dict(kind="in", wall=(30, 40, 70), floor=(150, 110, 70), items=[W("scoreboard", .5, .22, .14), G("basketball", .3, .07), W("goal_post", .85, .35, .1)]),
    "ai_lab": dict(kind="in", wall=(22, 30, 54), floor=(40, 48, 74), items=[G("server_rack", .2, .16), G("humanoid_robot", .7, .15), W("hologram", .5, .3, .1), W("training_loop", .88, .3, .08)]),
}
ROOM_NAMES = tuple(ROOMS)
WORDS = {"war": "war_zone", "military": "war_zone", "missile": "war_zone", "troops": "war_zone", "attack": "war_zone", "port": "shipping_port", "tariff": "shipping_port", "trade": "shipping_port", "export": "shipping_port", "import": "shipping_port", "supply": "shipping_port", "congress": "senate_floor", "senate": "senate_floor", "hearing": "senate_floor", "nifty": "stock_exchange_india", "sensex": "stock_exchange_india", "dalal": "stock_exchange_india", "ipo": "stock_exchange_india", "village": "village_india", "rural": "village_india", "msp": "village_india", "kirana": "street_market_india", "bazaar": "street_market_india", "upi": "street_market_india", "dentist": "dental_clinic", "dental": "dental_clinic", "fitness": "gym_fitness", "workout": "gym_fitness", "arena": "sports_arena", "cricket": "sports_arena", "ipl": "sports_arena", "ailab": "ai_lab", "robotics": "ai_lab", "model": "ai_lab", "training": "ai_lab", "company": "office", "work": "office", "ceo": "office", "business": "office", "meeting": "meeting_room", "servers": "server_room", "datacenter": "data_center_hall", "hack": "hacker_den", "hacker": "hacker_den", "cyber": "hacker_den",
         "science": "lab", "research": "lab", "hospital": "hospital_room", "doctor": "hospital_room", "health": "hospital_room", "school": "classroom", "student": "classroom", "court": "courtroom", "judge": "courtroom", "lawsuit": "courtroom", "trial": "courtroom",
         "news": "newsroom", "tv": "tv_studio", "press": "press_conference", "congress": "capitol_hall", "senate": "capitol_hall", "government": "capitol_hall", "politics": "capitol_hall", "stock": "trading_floor", "market": "trading_floor", "bank": "bank_lobby",
         "coffee": "cafe", "shop": "store_interior", "store": "store_interior", "retail": "store_interior", "warehouse": "warehouse_floor", "shipping": "warehouse_floor", "factory": "factory_floor", "manufacturing": "factory_floor", "home": "living_room", "house": "living_room",
         "bed": "bedroom", "sleep": "bedroom", "cooking": "kitchen", "kitchen": "kitchen", "remote": "home_office", "garage": "garage", "startup": "startup_garage", "gym": "gym", "book": "library", "hotel": "hotel_lobby", "airport": "airport_gate", "flight": "airport_gate",
         "subway": "subway_platform", "street": "street_day", "night": "street_night", "suburb": "suburb", "park": "park", "beach": "beach", "mountain": "mountain_view", "forest": "forest", "desert": "desert", "farm": "farm", "city": "city_skyline",
         "sports": "stadium_field", "construction": "construction_site", "launch": "launch_pad", "space": "space", "nasa": "launch_pad", "moon": "moon_surface", "ocean": "underwater", "sea": "underwater", "energy": "oil_field", "oil": "oil_field", "solar": "solar_farm",
         "conference": "stage_conference", "keynote": "stage_conference", "concert": "concert", "music": "concert", "movie": "movie_set", "film": "movie_set", "border": "border_checkpoint"}


def resolve_room(name):
    n = str(name or "").lower().strip().replace(" ", "_").replace("-", "_")
    if n in ROOMS:
        return n
    for w in n.split("_"):
        if w in WORDS:
            return WORDS[w]
    for key, room in WORDS.items():
        if len(key) > 3 and key in n:
            return room
    close = difflib.get_close_matches(n, ROOM_NAMES, 1, 0.6)
    return close[0] if close else None


def _sky(pen, top, bottom, y1):
    pen.gradient(top, bottom, 0, y1)


def draw(pen, name, b=None):
    b = b or {}
    d = ROOMS[name]
    DW, DH = pen.DW, pen.DH
    fy = DH * FL
    kind = d["kind"]
    if kind == "in":
        wall = tuple(b.get("wall") or d["wall"]); floor = tuple(b.get("floor") or d["floor"])
        pen.rect(0, 0, DW, DH, wall, w=0)
        pen.rect(0, fy, DW, DH, floor, w=0)
        pen.rect(0, fy - 10, DW, fy + 4, tuple(max(0, c - 40) for c in wall), w=0)
        pen.line([(0, fy), (DW, fy)], INK, 4)
        for i in range(1, 7):  # floor boards
            pen.line([(DW * i / 7, fy), (DW * (i * 1.9 - 6) / 7 + DW / 2 - DW * 0.0, DH)], tuple(max(0, c - 18) for c in floor), 2)
    elif kind == "out":
        _sky(pen, tuple(b.get("top") or d["top"]), tuple(b.get("bottom") or d["bottom"]), fy)
        pen.rect(0, fy, DW, DH, tuple(b.get("floor") or d["floor"]), w=0)
        pen.line([(0, fy), (DW, fy)], INK, 4)
    elif kind == "space":
        pen.gradient(d["top"], d["bottom"], 0, DH)
        for i in range(60):
            pen.ellipse((i * 137 % 1000) / 1000 * DW, (i * 241 % 1000) / 1000 * DH * 0.8, 0.7 + (i % 3) * 0.5, 0.7 + (i % 3) * 0.5, (255, 255, 235), w=0)
        if d.get("ground"):
            pen.rect(0, fy, DW, DH, d["ground"], w=0)
            pen.line([(0, fy), (DW, fy)], INK, 4)
    elif kind == "water":
        pen.gradient(d["top"], d["bottom"], 0, DH)
        for i in range(14):
            pen.ellipse((i * 193 % 1000) / 1000 * DW, (i * 331 % 1000) / 1000 * DH, 6 + i % 4 * 3, 6 + i % 4 * 3, (190, 230, 255), w=2, outline=(230, 246, 255))
    k = min(1.0, DW / DH * 1.15)  # portrait frames are narrow: shrink the furniture so it fits side by side
    for nm, x, y, rf in d["items"]:
        if abs(y - (FL + 0.01 - 0.9 * rf)) < 1e-6:  # standing on the floor: keep its feet on the floor line after shrinking
            y = FL + 0.01 - 0.9 * rf * k
        prop(pen, nm, x * DW, y * DH, rf * DH * k)
