from toolbox_engine import *


def RUP(x, y, s, c="k"):
    """The rupee sign drawn as strokes (the font has no glyph for it)."""
    h = s * .5; w = s * .32; lw = max(3, int(s * 5))
    return [("l", [(x - w, y - h), (x + w, y - h)], lw, c), ("l", [(x - w, y - h * .5), (x + w, y - h * .5)], lw, c),
            ("a", x - w * .1, y - h * .25, w * .9, h * .3, 270, 450, lw, c),
            ("l", [(x - w, y - h * .0), (x + w * .9, y + h)], lw, c)]

# ---------- INDIA & MONEY (shared by every channel; Rupee Simplified leans on these) ----------
F = "india"
add(F, "rupee_sign", [*RUP(0, 0, 1.2)], A=(60, 160, 90), words="rupee inr indian money currency")
add(F, "rupee_coin", [circ(0, 0, .85, "y"), circ(0, 0, .65, "y", 2), *RUP(0, 0, 1.1, "N")], words="rupee coin change indian cash")
add(F, "rupee_note", [box(-.95, -.5, .95, .5, "A", .05), circ(0, 0, .28, "w", 2), *RUP(0, 0, .5, "N"), box(-.85, -.4, -.6, -.15, "w", .02, 2), box(.6, .15, .85, .4, "w", .02, 2)], A=(150, 200, 130), words="currency cash 500 note indian money")
add(F, "upi_phone", [box(-.45, -.95, .45, .95, "d", .1), box(-.37, -.8, .37, .75, "w", .04, 2), *RUP(0, -.4, .7, "A"), box(-.28, .05, .28, .3, "A", .08, 2), ("t", 0, .17, "PAY", .26, "w"), circ(0, .85, .05, "G", 1)], A=(60, 160, 90), words="upi gpay phonepe paytm digital payment scan")
add(F, "qr_scan", [box(-.8, -.8, .8, .8, "w", .08)] + [box(-.65 + i * .45, -.65 + j * .45, -.4 + i * .45, -.4 + j * .45, "k", 0, 1) for i in range(3) for j in range(3) if (i + j) % 2 == 0] + [("l", [(-.9, 0), (.9, 0)], 4, "r")], words="upi scan shop payment merchant")
add(F, "auto_rickshaw", [("p", [(-.85, .45), (-.85, -.2), (-.3, -.75), (.8, -.75), (.85, .45)], "y"), ("p", [(-.5, -.6), (-.5, -.1), (.2, -.1), (.2, -.6)], "z"), box(-.9, -.15, .85, .45, "A", .06)] + wheel(-.55, .55) + wheel(.55, .55), A=(40, 150, 90), words="tuk tuk transport indian city fare")
add(F, "temple", [("p", [(-.7, -.1), (0, -.9), (.7, -.1)], "o"), box(-.55, -.1, .55, .8, "n", .03), box(-.15, .25, .15, .8, "N", .03), box(-.8, .8, .8, .9, "G", 0), ("l", [(0, -.9), (0, -1.0)], 4, "y")], words="mandir religion festival worship diwali")
add(F, "kirana_shop", [box(-.9, -.35, .9, .85, "n", .03), ("p", [(-.95, -.35), (-.8, -.8), (.8, -.8), (.95, -.35)], "A"), box(-.6, -.05, .6, .45, "w", .02, 2), box(-.7, .45, .7, .85, "N", 0)] + [box(-.5 + i * .35, -.05, -.3 + i * .35, .2, c, 0, 1) for i, c in enumerate(("r", "y", "b"))], A=(220, 80, 60), words="grocery store local shop retail small business")
add(F, "tiffin", [box(-.55, -.2, .55, .3, "G", .05), box(-.55, -.65, .55, -.2, "g", .05), box(-.55, .3, .55, .75, "g", .05), ("a", 0, -.65, .4, .25, 180, 360, 6, "G"), ("l", [(-.55, 0), (.55, 0)], 3, "d")], words="lunch box dabba food home office")
add(F, "chai_cup", [("p", [(-.55, -.2), (.55, -.2), (.4, .6), (-.4, .6)], "w"), ("a", .55, .1, .25, .25, 270, 450, 6, "w"), ("e", 0, -.2, .55, .12, "n"), box(-.5, .6, .5, .7, "g", .03), ("l", [(-.15, -.3), (-.05, -.7)], 3, "g"), ("l", [(.15, -.3), (.25, -.7)], 3, "g")], words="tea indian break morning cutting")
add(F, "cricket_bat", [("p", [(-.18, -.9), (.18, -.9), (.3, .3), (-.3, .3)], "n"), box(-.07, .3, .07, .85, "A", .03), ("l", [(-.1, -.5), (.1, -.5)], 3, "N")], A=(180, 70, 60), words="cricket ipl sport india match")
add(F, "cricket_ball", [circ(0, 0, .8, "r"), ("a", -.9, 0, .9, .9, -35, 35, 4, "w"), ("a", .9, 0, .9, .9, 145, 215, 4, "w")], words="cricket ipl sport bowling")
add(F, "gold_bangle", [("a", 0, 0, .8, .8, 0, 360, 14, "y"), ("a", 0, 0, .55, .55, 0, 360, 5, "N")], words="gold jewellery wedding ornament investment")
add(F, "gold_coin_pile", [circ(-.4, .45, .35, "y"), circ(.2, .5, .35, "y"), circ(-.1, .0, .35, "y"), circ(.45, .0, .3, "y"), *RUP(-.1, 0, .35, "N")], words="gold sgb treasure savings jewellery")
add(F, "ration_card", [box(-.9, -.6, .9, .6, "A", .06), circ(-.5, -.1, .22, "w", 2), box(-.1, -.4, .7, -.3, "w", 0, 1), box(-.1, -.15, .7, -.05, "w", 0, 1), box(-.1, .1, .5, .2, "w", 0, 1)], A=(240, 160, 70), words="aadhaar identity government id pan kyc")
add(F, "aadhaar_fingerprint", [box(-.85, -.6, .85, .6, "w", .06), ("a", -.3, 0, .3, .35, 180, 360, 4, "A"), ("a", -.3, 0, .18, .2, 180, 360, 4, "A"), box(.1, -.4, .75, -.3, "A", 0, 1), box(.1, -.15, .75, -.05, "A", 0, 1)], A=(225, 90, 70), words="aadhaar kyc biometric identity")
add(F, "sensex_bull", [("e", 0, .1, .7, .45, "n"), ("p", [(.5, -.1), (.8, -.55), (.65, -.15)], "w"), ("p", [(-.55, -.1), (-.85, -.5), (-.7, -.1)], "w"), box(-.5, .4, -.38, .85, "N", 0), box(.38, .4, .5, .85, "N", 0), circ(.5, -.1, .06, "k")], words="sensex nifty bull market stock rally dalal street")
add(F, "nifty_bear", [("e", 0, .1, .7, .45, "N"), circ(.55, -.15, .3, "N"), circ(.45, -.4, .1, "N"), circ(.7, -.4, .1, "N"), box(-.5, .4, -.38, .85, "N", 0), box(.38, .4, .5, .85, "N", 0), circ(.62, -.15, .04, "k")], words="bear market crash fall nifty sensex")
add(F, "sip_plant", [box(-.5, .45, .5, .85, "o", .06), ("l", [(0, .45), (0, -.3)], 6, "G"), ("p", [(0, -.1), (-.6, -.25), (-.4, -.6)], "A"), ("p", [(0, -.3), (.6, -.45), (.4, -.8)], "A"), ("t", 0, .65, "SIP", .3, "w")], A=(90,180,90), words="mutual fund sip compounding growth monthly invest")
add(F, "fd_certificate", [box(-.9, -.65, .9, .65, "w", .04), box(-.75, -.5, -.1, -.4, "G", 0, 1), ("t", .3, 0, "FD", .6, "A"), circ(-.5, .3, .2, "y", 2), ("l", [(-.1, .35), (.7, .35)], 3, "G")], A=(70, 150, 220), words="fixed deposit bank interest savings")
add(F, "loan_emi", [box(-.8, -.8, .8, .8, "w", .06), ("t", 0, -.45, "EMI", .45, "R"), ("l", [(-.55, 0), (.55, 0)], 3, "G"), ("l", [(-.55, .25), (.4, .25)], 3, "G"), ("l", [(-.55, .5), (.2, .5)], 3, "G")], words="loan debt monthly instalment credit home car")
add(F, "tax_form", [box(-.7, -.9, .7, .9, "w", .05), ("t", 0, -.6, "ITR", .4, "A"), ("l", [(-.5, -.25), (.5, -.25)], 3, "G"), ("l", [(-.5, 0), (.5, 0)], 3, "G"), ("l", [(-.5, .25), (.3, .25)], 3, "G"), circ(.35, .6, .18, "r", 2)], A=(70, 120, 200), words="income tax return gst filing deduction 80c")
add(F, "gst_invoice", [box(-.7, -.9, .7, .9, "w", .05), ("t", 0, -.65, "GST", .4, "A"), ("l", [(-.5, -.3), (.5, -.3)], 3, "G"), ("l", [(-.5, -.05), (.5, -.05)], 3, "G"), ("t", .25, .5, "18%", .35, "R")], A=(90, 160, 90), words="tax bill invoice business shop")
add(F, "credit_score_meter", [("a", 0, .3, .85, .85, 180, 360, 14, "G"), ("a", 0, .3, .85, .85, 180, 300, 14, "A"), ("l", [(0, .3), (.45, -.2)], 6, "d"), circ(0, .3, .1, "d"), ("t", 0, .7, "CIBIL", .3, "N")], A=(80, 190, 110), words="cibil score loan credit rating")
add(F, "salary_slip", [box(-.75, -.9, .75, .9, "w", .04), ("l", [(-.55, -.6), (.2, -.6)], 4, "A"), ("l", [(-.55, -.3), (.55, -.3)], 3, "G"), ("l", [(-.55, -.05), (.55, -.05)], 3, "G"), ("l", [(-.55, .2), (.55, .2)], 3, "G"), box(-.55, .45, .55, .75, "y", .03), *RUP(0, .6, .3, "N")], A=(80, 150, 220), words="salary payslip income job paycheque ctc")
add(F, "rbi_building", [("p", [(-.9, -.25), (0, -.8), (.9, -.25)], "G"), box(-.85, -.25, .85, -.15, "g", 0)] + [box(-.7 + i * .35, -.1, -.58 + i * .35, .65, "w", 0, 2) for i in range(5)] + [box(-.95, .65, .95, .85, "G", 0)], words="reserve bank central bank rate repo policy")
add(F, "train_indian", [box(-.9, -.55, .6, .5, "A", .1), ("p", [(.6, -.55), (.95, .1), (.95, .5), (.6, .5)], "A")] + [box(-.75 + i * .4, -.35, -.5 + i * .4, -.05, "z", .02, 2) for i in range(4)] + [circ(-.6, .62, .13, "d"), circ(-.1, .62, .13, "d"), circ(.4, .62, .13, "d")], A=(60, 110, 190), words="railway irctc vande bharat ticket journey travel")
add(F, "metro_station", [box(-.8, -.5, .8, .7, "A", .06), box(-.65, -.35, .65, -.1, "w", .02, 2), ("t", 0, -.22, "METRO", .3, "A"), box(-.2, .1, .2, .7, "d", .03), ("l", [(-.9, .8), (.9, .8)], 5, "G")], A=(150, 70, 180), words="metro transit commute city delhi")
add(F, "ev_scooter", [*wheel(-.6, .55, .25), *wheel(.6, .55, .25), ("p", [(-.6, .55), (-.1, .1), (.35, .1), (.6, .55)], "A"), ("l", [(.35, .1), (.45, -.45), (.7, -.5)], 5, "d"), box(-.4, -.1, .15, .15, "d", .04), ("p", [(.05, -.05), (-.1, -.2), (.1, -.05)], "y")], A=(80, 190, 130), words="electric vehicle ev ola ather scooter petrol")
