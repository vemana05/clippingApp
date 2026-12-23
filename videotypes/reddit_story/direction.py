"""Episode casting, location continuity and camera-safe portrait compositions."""

import json
import random
from .cartoon import (
    path,
    rect,
    dot,
    group,
    black,
    sky,
    drawings,
    face,
    phone,
    room,
    rain,
    sign,
    gold,
    hand,
    rec,
    door,
    clockface,
    truck,
    dial,
    spade,
    stone,
    ground,
)
from .storyboard import SceneError


def cast_for(dest):
    used = set()
    for file in dest.parent.glob("*/storyboard.json"):
        if file.parent == dest:
            continue
        try:
            for identity in json.loads(file.read_text()).get("cast_ids", []):
                used.add(identity)
        except (ValueError, OSError):
            continue
    result = []
    for slot in range(3):
        for k in range(960):
            # Different silhouettes, facial proportions, accessories and palettes.
            n = (k * 137 + slot * 3) % 960
            if (slot == 2) != (n % 8 in (2, 5, 6)):
                continue
            if n not in used and all(n % 8 != x % 8 for x in result):
                result.append(n)
                break
        else:
            raise SceneError("All character designs have been used.")
    return result


def portrait(n, alarm=False, call=False, uniform=False):
    style = n % 8
    skin = ["#c88456", "#a96045", "#e1ab78", "#f5ba87", "#804437"][
        (n // 8 + style * 2) % 5
    ]
    hair = [
        "#251827",
        "#973a20",
        "#d9a450",
        "#211423",
        "#39252a",
        "#47202c",
        "#ce7543",
        "#373542",
    ][(style + n // 40) % 8]
    coat = [
        "#13758a",
        "#b15624",
        "#377159",
        "#8b394d",
        "#b87726",
        "#463c79",
        "#405574",
        "#913d24",
    ][style]
    w = [0.92, 1.06, 0.85, 1, 0.95, 1.14][(n // 40 + style) % 6]
    ink = "#100f20"
    a = path(coat, "M34 804L54 467Q60 425 174 398L242 396Q365 421 378 463L401 803Z")
    a += path(
        "#130f28",
        "M45 800L81 463L117 598L109 490L154 770Z M379 721L342 457L314 535L272 801Z",
        0,
    )
    a += path(skin, "M171 337L167 415L213 461L258 404L248 337Z")
    a += path(
        "#ffdcab",
        "M163 392L212 457L169 483L127 414Z M263 389L212 457L267 482L298 411Z",
        3,
    )
    a += path("none", "M212 457L213 800", 3)
    if uniform:
        a += rect(260, 513, 60, 28, "#e1b667") + path(
            "none", "M269 524H311M269 532H294", 2
        )
    if not uniform:
        a += path(coat, "M98 427L157 399Q213 502 277 397L321 423L303 507L137 509Z", 0)
        a += path("none", "M158 403Q213 516 282 402", 3)
    h = ""
    if style in (0, 4):
        h += dot(274, 135, 66, hair)
    if style in (1, 3, 7):
        h += path(
            hair,
            "M98 410L108 215Q122 91 226 108Q345 127 333 250L366 443L282 411L232 292L158 400Z",
        )
    if style == 3:
        for i in range(8):
            h += dot(117 + 24 * i, 178 - ((i * (7 - i)) * 4), 47, hair)
    h += dot(122, 285, 23, skin) + dot(309, 285, 23, skin)
    jaw = 408 if style in (2, 5, 6) else 390
    h += path(
        skin,
        f"M120 216Q137 118 239 143Q325 157 310 270L294 332Q254 {jaw} 216 {jaw}Q177 {jaw} 136 327Z",
    )
    h += path(
        "#39132966",
        "M120 209L282 194L162 260L170 323L214 390L151 345Z M234 254L244 315L202 316L226 301Z",
        0,
    )
    h += path(
        hair,
        [
            "M118 271Q61 144 201 112Q339 87 321 274L280 179Q233 224 139 212Z",
            "M111 272Q85 111 234 116Q338 112 323 264L263 165Q206 247 111 272",
            "M122 272L99 148L130 155L134 106L161 129L268 101L323 165L305 259L283 186L141 199Z",
            "M110 254Q64 124 222 109Q358 129 323 268L287 203Q262 250 235 196Q182 245 152 195Z",
            "M111 270Q71 127 222 112Q341 116 321 266L294 197L272 230L225 179L166 221L143 198Z",
            "M115 264L105 195Q123 123 152 167L136 256Z M287 178Q332 145 313 269Z",
            "M117 260Q73 168 144 147L110 126Q353 56 317 251L272 196L151 210Z",
            "M107 310Q80 113 216 105Q362 110 326 291L275 224L235 221L213 190L205 222L136 232Z",
        ][style],
    )
    for x, d in [(175, 1), (260, -1)]:
        h += group(
            f"translate({x} 266) scale({d} 1)",
            path(
                "#ffe5bf",
                (
                    "M-30 1Q0 -34 28 2Q-1 28 -30 1Z"
                    if alarm
                    else "M-32 -5Q0 -15 28 2Q-1 23 -32 -5Z"
                ),
                3,
            )
            + dot(4, 0, 6 if alarm else 9, ink)
            + path(
                ink,
                (
                    "M-33 -24L24 -39L27 -32L-30 -19Z"
                    if alarm
                    else "M-31 -28L29 -18L28 -11L-35 -22Z"
                ),
                1,
            ),
        )
        if (style + n // 80) % 4 == 0:
            h += f'<circle cx="{x}" cy="266" r="37" stroke="#1c172a" stroke-width="6" fill="#a0e8eb19"/>'
    if (style + n // 80) % 4 == 0:
        h += path("none", "M211 264H224")
    h += path(
        ink,
        (
            "M193 350Q218 315 241 350Q224 368 193 350Z"
            if alarm
            else "M185 342Q224 335 246 345L211 345Z"
        ),
        2,
    )
    if style in (2, 5):
        h += path(hair, "M162 349Q194 306 216 325Q249 305 274 349L216 335Z")
    if style in (1, 4, 7):
        h += dot(123, 313, 8, gold) + dot(307, 313, 8, gold)
    a += group(f"translate(216 0) scale({w} 1) translate(-216 0)", h)
    if call:
        a += phone.replace("#c28165", skin)
    return a


def glow(x, y, r, c):
    return "".join(
        f'<circle cx="{x}" cy="{y}" r="{r*i/9}" fill="{c}" opacity=".055"/>'
        for i in range(1, 10)
    )


def neon():
    a = sky + rect(-4, 394, 446, 410, "#172539") + rect(-6, 295, 443, 155, "#613036")
    for x in range(-24, 470, 84):
        a += (
            rect(x, 329, 45, 109, "#162536")
            + rect(x + 49, 340, 32, 66, "#ed8051")
            + dot(x + 33, 383, 3, gold)
        )
        a += path("#ec614930", f"M{x+47} 451h30l50 318h-91Z", 0)
    a += (
        rect(-6, 278, 447, 19, "#ee614c")
        + rect(86, 64, 14, 394, black)
        + rect(58, 108, 315, 111, "#591723")
        + sign("MOTEL", 187, 70)
    )
    a += glow(226, 167, 180, "#ff5026") + glow(304, 361, 98, "#ff904f")
    return a + rain


def lobby():
    a = rect(-6, -5, 450, 790, "#392333") + rect(18, 95, 240, 380, "#192139")
    for x in range(27, 245, 41):
        for y in range(110, 422, 52):
            a += rect(x, y, 38, 50, "#694745") + dot(x + 18, y + 18, 4, gold)
            if (x + y) % 3:
                a += path("#e9944e", f"M{x+14} {y+22}h10v21h-10Z", 1)
    a += (
        rect(265, 90, 175, 400, "#163348")
        + rect(266, 294, 178, 8, black)
        + rect(337, 94, 7, 372, black)
    )
    a += rect(5, 475, 437, 300, "#834130") + rect(-5, 473, 446, 31, "#da864b")
    a += path("#ffb058", "M264 183L289 97L356 97L381 183Z") + glow(
        326, 190, 132, "#ff9f44"
    )
    return a


def hallway():
    a = (
        sky
        + rect(156, 220, 120, 234, "#2c1529")
        + path("#702932", "M0 768L158 436H273L432 768Z")
    )
    for j in range(4):
        x = 15 + j * 41
        y = 68 + j * 41
        z = 658 - j * 61
        for flip in ("", "translate(432 0) scale(-1 1)"):
            a += group(
                flip,
                path("#352234", f"M{x} {y}l32 29V{z-44}L{x} {z}Z")
                + dot(x + 21, 343, 5, gold),
            )
        a += rect(152 + j * 14, 39 + j * 52, 128 - j * 28, 10, "#ffc576")
    return a + glow(210, 167, 167, "#ff963f")


LOCATIONS = {
    "motel": "hotel desk truck hall receiver clock clock2 office line",
    "gym": "poster letter locker earring mirror handprint desk",
    "cemetery": "bell graves rope logbook nine glove signature taken",
    "elevator": "lift panel stairs seven open close shadow double",
    "apartment": "porch camera monitor old fear lock chain hand fridge freezer self",
}
COMMON = "woman phone panic guard tears key note look"


def stage(beats):
    if beats and beats[0][0] == "cross":
        return "forest road"
    names = {n for n, _ in beats}
    if names & {"hotel", "truck", "office", "hall"}:
        return "motel"
    if names & {"locker", "mirror", "poster"}:
        return "gym"
    if names & {"graves", "bell", "nine"}:
        return "cemetery"
    if names & {"lift", "stairs", "panel"}:
        return "elevator"
    return "apartment"


def frame(beats, i, ids, place):
    if beats[0][0] == "cross":
        from .road import shot

        return shot(beats[i][0], ids)
    name, line = beats[i]
    lead, guest, man = ids
    base = {
        "gym": drawings["locker"],
        "motel": lobby(),
        "cemetery": drawings["graves"],
        "elevator": drawings["stairs"],
        "apartment": door,
    }[place]
    if any(k == "proof" for k, _ in beats):
        custom = missing_art(name, base, guest, man, i)
        if custom:
            return custom
    art = drawings[name]
    for male in [True, False]:
        for alarm in [True, False]:
            art = art.replace(
                face(male, alarm),
                portrait(
                    (
                        man
                        if male
                        else (
                            guest
                            if name in ("poster", "open", "close", "double")
                            else lead
                        )
                    ),
                    alarm,
                ),
            )
    art = art.replace(room, base).replace(phone, phone.replace("#c28165", "#b67e64"))
    if name in ("phone", "guard", "tears"):
        art = base + portrait(
            lead if name == "phone" else man, name == "tears", True, place == "motel"
        )
    if name == "hotel":
        art = neon()
    if name == "hall":
        art = hallway() + group("translate(93 83) scale(.57)", portrait(guest, True))
    if name == "desk" and place == "gym":
        art = (
            base
            + rect(-3, 406, 439, 377, "#3d2428")
            + group("translate(85 223) scale(.6)", drawings["letter"])
        )
    if place == "gym":
        if name == "poster":
            art = base + rect(42, 90, 348, 510, "#5a2828") + sign("MISSING", 158, 47)
            art += group("translate(83 134) scale(.61)", portrait(guest))
            from .cartoon import birds

            for x in (111, 228):
                art += group(f"translate({x} 266) scale(.21)", birds)
            art += rect(43, 488, 346, 112, black) + sign("CALL NOW", 549, 34)
        if name == "handprint" or (name == "panic" and "palm" in line):
            art = drawings["mirror"] + path(
                "#48687999",
                "M175 390Q147 355 128 300Q133 286 151 307L165 325L151 242Q156 222 169 237L187 303L181 217Q187 193 200 216L207 295L219 209Q235 197 237 224L230 302L254 240Q270 228 271 250L250 331L242 388Z",
                1,
            )
        if name == "letter":
            art = base + group("translate(50 88) scale(.78)", art[len(base) :])
        if name == "guard":
            art = sky + portrait(man, False, True) + rain
        if name == "panic" and "palm" in line:
            art += path(
                "#9c5438",
                "M168 780L172 418L148 359L144 294Q146 278 160 294L178 339L168 229Q177 212 187 232L200 305L203 206Q212 189 222 210L225 301L242 224Q255 213 260 229L249 319L289 267Q302 266 297 285L269 344L242 424L290 780Z",
            )
            art += path("#b15624", "M146 780L157 446L264 446L344 780Z")
            art += path("none", "M174 373Q192 324 246 348M177 389L216 375", 2)
        if name == "mirror" and "breathing" in line:
            art = (
                drawings["mirror"]
                + '<g opacity=".42">'
                + portrait(guest, True)
                + '</g><ellipse cx="210" cy="341" rx="71" ry="45" fill="#d6f9fe" opacity=".6"/>'
            )
    if place == "motel":
        desk = rect(-3, 498, 440, 300, "#6c3028") + rect(-3, 486, 440, 28, "#cf8251")
        if name == "desk":
            art = (
                base
                + group(
                    "translate(46 32) scale(.79)", portrait(lead, False, i > 0, True)
                )
                + desk
            )
            if "wrist" in line:
                art = (
                    base
                    + desk
                    + group("translate(40 30) scale(.84)", dial[len(room) :])
                )
                art += path(
                    "#c88456",
                    "M128 770L181 417L198 350L244 293L260 310L232 368L270 353L278 372L238 450L252 770Z",
                )
                art += path("#13758a", "M94 788L146 548L258 554L293 784Z")
                art += path(
                    "#f5ba87",
                    "M464 418L278 410L220 399L153 423L137 460L155 501L199 509L221 493L184 470L192 448L237 440L289 493L468 529Z",
                )
                art += path("#8b394d", "M436 378L313 397L305 520L440 570Z")
                art += path("none", "M145 471L181 458M153 487L185 472", 3)
        if name == "panic":
            art = hallway() + portrait(guest, True)
        if name == "receiver":
            art = hallway() + portrait(guest, True, True)
            if "cell" in line:
                art += group(
                    "translate(70 130) scale(.7)",
                    rect(45, 384, 110, 194, black) + rect(55, 398, 90, 150, "#74d2d5"),
                )
        if name == "truck":
            art = neon() + truck[truck.index(ground) + len(ground) :]
            if "boss" in line:
                art += group(
                    "translate(135 122) scale(.69)", portrait(man, uniform=True)
                )
            else:
                art += (
                    rect(50, 0, 14, 768, black)
                    + rect(355, 0, 14, 768, black)
                    + path(
                        black,
                        "M138 384L123 456L93 502L112 509L154 462L191 494L207 464L165 429L171 392L198 414L212 401L161 363Z",
                    )
                    + dot(151, 347, 18, black)
                )
        if name == "note":
            art = (
                base
                + portrait(man, uniform=True)
                + rect(80, 422, 274, 118, "#fbdba3")
                + path("none", "M103 450H208M103 468H299M208 502H315", 3)
                + group(
                    "translate(-56 208) scale(.73)", hand.replace("#7e9f9a", "#ad623a")
                )
            )
        if name == "office":
            art += path("none", "M50 763Q68 572 168 599L183 632", 9)
    if name != "poster" and any(n == name for n, _ in beats[:i]):
        art = group("translate(-28 -36) scale(1.13)", art)
    return art


def missing_art(name, base, guest, man, i):
    from .cartoon import birds

    chipped = birds + path("#18223b", "M94 236L132 264L112 270Z", 1)

    def pair(scale, x, y):
        return group(
            f"translate({x} {y}) scale({scale})",
            dot(213, 202, 29, gold)
            + chipped
            + group("translate(590 0) scale(-1 1)", dot(213, 202, 29, gold) + birds),
        )

    counter = (
        base + rect(-12, 443, 460, 350, "#573337") + rect(-12, 427, 460, 33, "#b36742")
    )
    purple = rect(249, 267, 80, 75, "#8e44bb") + path(
        "#fbd899",
        "M259 306H271V288H282V300H296V288H309V306H320V314H309V331H296V320H282V331H271V314H259Z",
        1,
    )
    if name == "locker":
        return (
            base
            + rect(0, 434, 432, 375, "#526379")
            + path("#b5d2d4", "M36 510Q195 456 397 510L349 617H79Z")
            + path("none", "M213 517V381Q212 335 252 346V396", 15)
            + dot(221, 567, 18, black)
        )
    if name == "poster" and i > 0:
        return (
            base
            + group("translate(-38 16) scale(.83)", portrait(man))
            + group(
                "translate(165 225) scale(.53)",
                rect(30, 50, 349, 471, "#66363a")
                + group("translate(69 60) scale(.62)", portrait(guest))
                + sign("MISSING", 124, 46),
            )
        )
    if name == "stamp":
        return counter + group(
            "translate(-360 -284) scale(2)",
            rect(210, 220, 155, 165, "#f3d591") + purple,
        )
    if name == "letter":
        return (
            counter
            + rect(60, 251, 290, 198, "#f3d591")
            + purple
            + path("none", "M94 375H276M94 393H194", 3)
        )
    if name == "desk":
        return (
            base
            + group("translate(43 67) scale(.8)", portrait(man))
            + rect(-3, 490, 440, 290, "#60393a")
        )
    if name == "guard":
        return counter + portrait(man, True)
    if name == "earring":
        return (
            rect(-5, -5, 450, 780, "#153244")
            + glow(215, 324, 222, "#58cbc3")
            + pair(0.60, 36, 135)
        )
    if name == "rescue":
        return (
            base
            + rect(61, 108, 308, 501, "#101424")
            + group("translate(96 167) scale(.55)", portrait(guest, True))
            + path("#263e55", "M0 78L140 186L127 645L0 734Z")
            + glow(269, 253, 177, "#ffdc93")
            + glow(29, 454, 203, "#1753ff")
        )
    if name == "room":
        return (
            counter
            + group(
                "translate(44 38) scale(.64)",
                rect(86, 214, 260, 187, black)
                + rect(119, 175, 92, 45, black)
                + dot(216, 306, 79, "#606475")
                + dot(216, 306, 56, "#16243a")
                + dot(197, 285, 13, "#9ccbdf"),
            )
            + rect(39, 409, 198, 121, "#edc689")
            + rect(169, 449, 208, 131, "#632e28")
            + pair(0.32, 178, 370)
        )
    if name == "survivor":
        return (
            rect(-6, -6, 450, 800, "#88a5aa")
            + rect(20, 82, 390, 21, "#f5e6c9")
            + rect(62, 175, 306, 405, "#d1d3c2")
            + group("translate(58 72) scale(.72)", portrait(guest))
            + path("#407885", "M-5 459Q172 394 440 473V780H-5Z")
        )
    if name == "proof":
        return (
            base
            + rect(52, 90, 328, 498, "#5a2828")
            + group("translate(89 114) scale(.58)", portrait(guest))
            + rect(52, 455, 329, 163, "#12222d")
            + sign("FOUND", 176, 48)
            + pair(0.35, 108, 411)
            + glow(215, 518, 139, "#ffcc66")
        )
