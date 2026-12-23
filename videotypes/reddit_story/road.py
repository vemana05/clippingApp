"""Mile Twelve. Layered ink backgrounds and close-ups for a storm at dusk."""

from .cartoon import path, rect, dot, group, sky, gold, black, rain, sign, rec
from .direction import portrait, glow
import random, math

ink = "#071523"
orange = "#e16127"


def p(color, d):
    return path(color, d, 0)


def forest():
    rng = random.Random(17)
    a = sky + dot(290, 183, 54, "#ffebbd") + glow(291, 180, 140, "#ffe7a7")
    for y, c in [(170, "#496678"), (235, "#263f55"), (310, "#102a37")]:
        a += p(c, f"M0 {y}L103 {y-74}L233 {y+14}L341 {y-33}L432 {y+19}V440H0Z")
    for k, c in enumerate(["#204055", "#112635", "#071823"]):
        for x in range(-10, 460, 18 + 9 * k):
            h = rng.randint(38, 185) + max(0, 135 - abs(210 - x)) * 2
            a += group(
                f"translate({x} {h}) scale({.44+.28*k})",
                p(
                    c,
                    "M0 0L-22 67L-9 62L-36 112L-17 108L-52 180L-16 169L-57 233H-6V394H7V231H54L18 166L46 177L19 105L33 112L11 56L23 69Z",
                ),
            )
    return a


woods = forest()
asphalt = (
    woods
    + p("#182538", "M0 378H432V768H0Z")
    + p("#344655", "M0 684L203 372H234L451 685V768H0Z")
    + p("#e8c16d", "M211 768L216 377L226 768Z")
)
for i in range(24):
    asphalt += p("#a4d6c635", f"M{(59*i)%366} {411+14*i}l{24+i} -2 18 3Z")
water = woods + p("#205169", "M0 361H432V768H0Z")
for i in range(42):
    water += p("#8ec5c889", f"M{(97*i)%421} {374+9*i}l{19+i} -4 36 4 -33 1Z")
rail = path("#738c93", "M-23 409L262 355L258 383L-4 492Z") + path(
    "#233541", "M63 470L93 459L85 611L65 609Z"
)
cross = path("#deb681", "M185 552V315H104V269H185V176H230V269H311V315H230V552Z") + p(
    "#72423a", "M226 178H213V287H307V311H226V551H212L219 299H175L225 297Z"
)
drain = (
    rect(66, 344, 300, 217, "#738692")
    + rect(81, 359, 270, 185, ink)
    + "".join(rect(100 + 36 * i, 358, 12, 188, "#617685") for i in range(7))
)


def flowers():
    a = ""
    for i, (x, y) in enumerate(
        [(177, 389), (253, 405), (210, 360), (221, 427), (145, 433)]
    ):
        a += path("none", f"M207 542L{x} {y}", 5)
        for j in range(6):
            a += dot(
                x + 14 * math.cos(j * 1.047),
                y + 14 * math.sin(j * 1.047),
                12,
                "#ffcf85" if i % 2 else "#ee593b",
            )
        a += dot(x, y, 8, "#9d3528")
    return a + path("#d19455", "M174 469L246 464L226 540H198Z")


bouquet = flowers()
truck = (
    rect(35, 407, 76, 179, ink)
    + rect(322, 407, 76, 179, ink)
    + path(orange, "M22 474V341L68 297L102 172H327L363 298L409 344V476Z")
    + path("#15354b", "M89 294L117 191H312L343 294Z")
    + p("#60909266", "M130 194H175L122 291H99Z M181 194H194L140 291H129Z")
    + rect(139, 133, 146, 36, ink)
    + rect(145, 138, 62, 25, "#ffc664")
    + rect(219, 138, 61, 25, "#ff9b28")
    + path("#ab3519", "M32 342L402 342L354 310H72Z")
    + rect(127, 370, 180, 91, ink)
)
for y in range(380, 454, 17):
    truck += rect(133, y, 168, 8, "#47606c")
for x in [81, 352]:
    truck += (
        rect(x - 39, 370, 78, 53, "#ffecae")
        + p("#ffda7744", f"M{x-39} 425H{x+39}L{x+117} 768H{x-139}Z")
        + glow(x, 405, 113, "#ffd473")
    )
truck += (
    rect(23, 467, 384, 23, "#748589")
    + rect(42, 436, 75, 18, "#ff8f24")
    + rect(317, 436, 75, 18, ink)
)
shard = path(
    "#ff932d", "M141 233L255 205L284 286L244 305L266 361L172 424L123 346Z"
) + p("#ffdc80", "M147 240L250 217L151 263L143 324Z")
camera = (
    rect(133, 200, 175, 224, "#374538")
    + dot(220, 287, 64, ink)
    + dot(220, 287, 37, "#2d5070")
    + dot(205, 273, 11, "#abc2cc")
    + dot(258, 390, 9, "#ff3b25")
)
shoulder = (
    woods
    + p("#253c3e", "M0 375H432V768H0Z")
    + p("#456070", "M370 373L560 436L428 742L341 712Z")
)
for j in range(65):
    x = (43 * j) % 337
    y = 401 + j * 6
    shoulder += p("#122731", f"M{x} {y}l-9 -31 12 23 9 -34 -6 42Z")


def shot(name, ids):
    dad = portrait(ids[2])
    if name == "cross":
        return shoulder + rail + cross + bouquet + rain
    if name == "bend":
        return (
            asphalt
            + rail
            + rect(269, 167, 17, 341, ink)
            + rect(215, 199, 129, 134, "#245954")
            + group("translate(63 0)", sign("MILE", 248, 25) + sign("12", 309, 62))
            + rain
        )
    if name == "river":
        return water + rail + rain
    if name == "bunch":
        return (
            shoulder
            + drain
            + group("translate(-57 -33) rotate(-26 210 450)", bouquet)
            + rain
        )
    if name == "tape":
        return (
            woods
            + rect(103, 0, 224, 774, "#392932")
            + rect(93, 254, 237, 43, "#735947")
            + camera
            + rain
        )
    if name == "pickup":
        return asphalt + truck + rain
    if name == "driver":
        return asphalt + dad + rain + rec
    if name == "walk":
        return (
            asphalt + group("translate(32 67) scale(.88)", dad) + bouquet + rain + rec
        )
    if name == "drain":
        return (
            woods
            + group("translate(64 38) scale(.67)", dad)
            + group("translate(0 93)", drain)
            + rain
            + rec
        )
    if name == "radio":
        return (
            asphalt
            + portrait(ids[0], True, True)
            + glow(16, 317, 196, "#4287ff")
            + glow(424, 391, 193, "#fd2532")
        )
    if name == "search":
        return (
            shoulder
            + drain
            + glow(50, 315, 218, "#387fff")
            + glow(390, 320, 205, "#ff3221")
            + group(
                "rotate(-11 210 371)",
                rect(-40, 347, 530, 66, gold)
                + sign("POLICE LINE", 392, 35).replace("#ffda83", ink),
            )
        )
    if name == "glass":
        return asphalt + glow(216, 300, 218, "#ffcd75") + shard
    if name == "lamp":
        return asphalt + group("translate(-780 -868) scale(2.84)", truck) + rain
    if name == "emptycar":
        return (
            water
            + group(
                "translate(93 342) scale(.54)",
                path("#952b28", "M28 329V229L78 201L112 104H312L346 201L402 249V329Z")
                + rect(129, 125, 165, 95, ink),
            )
            + p("#204a5d", "M0 495Q84 469 194 493T432 490V768H0Z")
            + rain
        )
    if name == "two":
        return (
            shoulder
            + drain
            + group("translate(-57 -33) rotate(-26 210 450)", bouquet)
            + glow(229, 151, 245, "#ffdcac")
        )
    return (
        shoulder
        + group(
            "translate(-36 -160) scale(1.52)",
            drain + group("translate(-57 -33) rotate(-26 210 450)", bouquet),
        )
        + glow(168, 193, 233, "#ffdcac")
    )
