import random as rng, json, math, re
import resvg_py
from .illustrate import camera
from .storyboard import SceneError

random = rng.Random(16)
sky = """<defs><linearGradient id="a" x2="0" y2="1"><stop stop-color="#051326"/><stop offset=".56" stop-color="#86c1bc"/><stop offset="1" stop-color="#102333"/></linearGradient></defs><rect width="432" height="768" fill="url(#a)"/>"""
rain = "".join(
    f'<path stroke="#bbf6fc" opacity=".28" d="M{random.randrange(450)} {random.randrange(768)}l-6 31"/>'
    for _ in range(245)
)


def path(c, d, w=4):
    return f'<path stroke="#090f1c" stroke-width="{w}" fill="{c}" d="{d}"/>'


black = "#0a1120"


def face(dad=False, panic=False):
    hair = "#87949d" if dad else "#12172a"
    shirt = "#9c3429" if dad else "#347066"
    a = path(shirt, "M50 820L72 479Q86 440 181 413L259 410Q361 438 367 478L410 820Z")
    if dad:
        a += path(
            "#561f29",
            "M88 456L126 442L128 780H85Z M300 434L336 448L354 800H314Z M69 516L371 516L375 546L68 546Z",
            1,
        )
    a += path(
        hair,
        (
            "M83 409L98 241Q117 130 231 150Q366 152 349 341L359 421L273 440L264 353L160 406Z"
            if not dad
            else "M115 270L100 196L121 202L123 162L150 174Q225 107 305 171L339 151L320 279Z"
        ),
    )
    a += path(
        "#db9c73",
        "M124 236L147 197L230 215L294 192L315 280L305 368L251 449L202 457L141 382Z",
    )
    a += path(
        "#8c5149",
        "M125 238L169 235L185 311L148 331L216 453L143 382Z M221 227L296 195L310 265L257 257L231 303L251 350L209 353L224 337Z",
        0,
    )
    if dad:
        a += path(
            "#647182",
            "M134 315L167 368L205 349L247 351L284 364L311 306L317 400L287 396L282 428L267 422L222 469L202 441L178 447L139 395Z",
        )
    else:
        a += path(
            hair,
            "M112 255L151 192L276 175L314 246L238 254L225 219L217 255L140 254L146 379L112 403Z",
        )
    for x in [180, 269]:
        a += f'<g transform="translate({x} 291)">'
        a += path(
            "#fff3ce",
            "M-29 0Q0 -35 29 0Q0 31 -29 0Z" if panic else "M-28 -6L29 -4Q1 29 -28 -6Z",
        )
        a += f'<circle r="{6 if panic else 10}" fill="#111323"/>'
        slope = 1 if x == 180 else -1
        a += f'<path stroke="#101422" stroke-width="10" d="M-31 {-26-slope*10}L30 {-26+slope*10}"/></g>'
    a += path(
        black,
        (
            "M199 392Q220 340 248 392L238 407H210Z"
            if panic
            else "M187 392L222 379L257 390L224 386Z"
        ),
    )
    return a


window = path(
    "#38262d",
    "M0 0H432V110H0Z M0 0H46V768H0Z M387 0H432V768H387Z M0 610H432V768H0Z M40 324H400V343H40Z",
)
room = sky + path("#152737", "M0 0H432V120H0Z M0 545H432V768H0Z")
phone = path(black, "M100 264L140 251L176 419L130 426Z") + path(
    "#c28165",
    "M95 460L72 355L122 319L140 338L106 367L151 358L158 380L112 395L157 391L157 420L126 470Z",
)
hand = path(
    "#7e9f9a",
    "M202 368L211 310L239 281L307 280L299 299L245 311L307 308L303 328L256 337L297 335L288 357L249 369L266 386L245 411Z",
)


def rect(x, y, w, h, c):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="#090f1c" stroke-width="5"/>'


def dot(x, y, r, c):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="#090f1c" stroke-width="5"/>'


def group(s, a):
    return f'<g transform="{s}">{a}</g>'


def zoom(a):
    return group("translate(-99 -103) scale(1.46)", a)


red = "#fc5237"
gold = "#ffc25c"
steel = "#4d6b78"
seven = path(red, "M187 172H248V187L215 246H195L229 188H187Z", 1)
lift = (
    room
    + rect(46, 142, 340, 490, steel)
    + rect(63, 162, 306, 455, "#233243")
    + rect(170, 53, 92, 78, black)
    + group("translate(86 -34) scale(.6)", seven)
)
doors = rect(64, 163, 152, 453, "#607783") + rect(216, 163, 152, 453, "#526774")
girl = group("translate(114 204) scale(.48)", face(False, True))
panel = (
    sky
    + rect(96, 94, 240, 574, steel)
    + "".join(dot(216, y, 60, red if y == 210 else "#273c49") for y in [210, 368, 526])
    + seven.replace(red, black)
)
stairs = (
    room
    + rect(51, 101, 330, 558, black)
    + "".join(
        rect(116 - 10 * i, 301 + i * 36, 200 + 20 * i, 36, "#384456") for i in range(11)
    )
    + path(steel, "M0 436L121 241V267L0 500Z M432 436L309 241V267L432 500Z")
)
killer = (
    dot(215, 160, 34, black)
    + path(black, "M155 301L166 207L214 175L264 202L283 301Z")
    + path("#784832", "M262 254L288 141L300 146L274 258Z")
    + path(steel, "M263 122L337 143V160L259 143Z")
)
door = (
    room
    + rect(52, 90, 328, 597, "#49303a")
    + rect(79, 122, 270, 514, "#75423c")
    + rect(109, 159, 211, 169, "#573037")
    + dot(300, 412, 24, gold)
)
lock = (
    rect(0, 0, 432, 768, "#60373b")
    + rect(103, 133, 226, 501, "#a77038")
    + dot(216, 288, 94, gold)
    + rect(147, 270, 138, 36, "#694039")
    + dot(216, 522, 60, "#e2aa59")
)
chain = (
    rect(0, 0, 432, 768, "#613836")
    + rect(280, 0, 33, 768, black)
    + rect(60, 265, 192, 86, gold)
    + rect(82, 295, 149, 20, black)
    + rect(324, 263, 42, 86, gold)
    + "".join(
        f'<ellipse cx="{i}" cy="{309+int(42*math.sin((i-92)/252*math.pi))}" rx="21" ry="11" fill="none" stroke="#c1d1d2" stroke-width="7"/>'
        for i in range(92, 350, 27)
    )
)
old = sky + face(True) + rain
rec = dot(83, 125, 10, red) + path(
    "none", "M49 169V91H118M317 91H383V169M49 578V650H118M317 650H383V578"
)
drawings = {
    "lift": lift + doors,
    "panel": panel,
    "woman": room + face(),
    "stairs": stairs,
    "seven": stairs + seven,
    "open": lift + girl,
    "double": room
    + face(False, True)
    + path("#387669", "M0 600L168 465L219 571L0 737Z")
    + dot(155, 538, 13, black),
    "panic": room + zoom(face(False, True)),
    "look": room
    + face(False, True)
    + group(
        "translate(122 60) rotate(-35 250 340)", hand.replace("#7e9f9a", "#db9c73")
    ),
    "shadow": stairs + killer,
    "close": lift
    + girl
    + rect(63, 162, 121, 455, steel)
    + rect(245, 162, 123, 455, steel),
    "porch": door + rain,
    "lock": lock,
    "old": old + rec,
    "monitor": door + rec,
    "chain": chain,
    "hand": chain + hand,
    "key": room
    + rect(45, 208, 340, 360, "#985b38")
    + path(gold, "M194 284H223V478H266V515H195Z")
    + dot(209, 279, 55, gold)
    + dot(209, 279, 22, black),
    "phone": room + face(False, True) + phone,
    "fear": sky
    + face(True, True)
    + path("#82c3ce", "M164 301L175 308L178 370L165 379Z", 1)
    + rain
    + rec,
    "camera": door
    + rect(82, 226, 267, 166, steel)
    + dot(218, 309, 76, black)
    + dot(218, 309, 43, "#485891")
    + dot(313, 253, 9, red),
}


def punch_in(source, target, i):
    """A tighter crop of the same painting, used as a second camera angle."""
    from PIL import Image

    with Image.open(source) as im:
        w, h = im.size
        cw, ch = int(w * 0.62), int(h * 0.62)
        x = [(w - cw) // 2, 0, w - cw][i % 3]
        y = int((h - ch) * 0.35)
        im.crop((x, y, x + cw, y + ch)).resize((w, h), Image.LANCZOS).save(target)


def scenes(beats, cues, duration, dest, log, boundaries=None, paintings=None):
    folder = dest / "illustrations"
    folder.mkdir()
    clean = lambda s: re.sub(r"[^a-z0-9]", "", s.casefold())
    log("Finding story beats")
    starts = [0]
    target = idx = offset = 0
    for name, line in beats[:-1]:
        target += len(clean(line))
        while idx < len(cues) and offset < target:
            offset += len(clean(cues[idx][1]))
            idx += 1
        while idx < len(cues) and not clean(cues[idx][1]):
            idx += 1
        if idx >= len(cues):
            raise SceneError("Could not time the cartoon. Please retry.")
        starts.append(round(cues[idx][0] * 30))
    if boundaries is not None:
        if len(boundaries) != len(beats):
            raise SceneError("Missing spoken beat.")
        starts = [round(t * 30) for t in boundaries]
    starts.append(math.ceil(duration * 30))
    if beats[0][0].startswith("lib_"):
        # Second-person short drawn from the library (see shorts.py).
        from .shorts import render as draw_short

        story = paintings[0]["story"]
        log("Animating scenes")
        from . import kit, tales

        if kit.available() or tales.is_tale(story):
            movie, stills = kit.render(beats, starts, dest, log, story, cues)
        else:
            movie, stills = draw_short(beats, starts, dest, log, story)
        story = {k: v for k, v in story.items() if not k.startswith("_")}
        shots = [
            dict(narration=line, picture=name[4:], shot_type=name, image=stills.get(name[4:]),
                 start_frame=starts[i], frames=starts[i + 1] - starts[i])
            for i, (name, line) in enumerate(beats)
        ]
        (dest / "storyboard.json").write_text(json.dumps(dict(model="Drawn library", fps=30, shots=shots, story=story)))
        return ["-i", movie], ""
    from .direction import stage, cast_for, frame

    from .cinema import BEATS, panel

    illustrated = beats == BEATS
    place = "railway station" if illustrated else stage(beats)
    ids = cast_for(dest)
    if not illustrated:
        # Cut-out puppet animation, drawn frame by frame (see animate.py).
        from .animate import render

        log("Animating scenes")
        picks = [(x or {}).get("anim") for x in paintings] if paintings else None
        movie, stills = render(beats, starts, dest, log, place, bool(paintings), picks)
        shots = [
            dict(
                narration=line,
                picture=(paintings[i]["image"] if paintings else name),
                shot_type=name,
                move=still["move"],
                label=still["label"],
                prompt="",
                image=still["image"],
                start_frame=starts[i],
                frames=starts[i + 1] - starts[i],
                seed=0,
                intensity="scary" if still["move"] in ("rise", "stare") else "tense",
            )
            for i, ((name, line), still) in enumerate(zip(beats, stills))
        ]
        (dest / "storyboard.json").write_text(
            json.dumps(
                dict(model="Cut-out animation", fps=30, shots=shots, cast_ids=ids, location=place)
            )
        )
        return ["-i", movie], "noise=alls=3:allf=t+u,"
    if paintings:
        from . import comfy
        from .cinema import paint_prompt

        log("Connecting to local ComfyUI")
        comfy.ensure()
    shots = []
    count = 0
    for i, (name, line) in enumerate(beats):
        log(f"Drawing scene {i+1} of {len(beats)} · {name}")
        pic = folder / f"scene{count:04}.png"
        desc, prompt, seed = name, line, i
        if paintings:
            plan = paintings[i]
            desc = plan["image"].strip() or name
            prompt = paint_prompt(place, name, desc, plan["actor"], ids, i, len(beats), line)
            seed = 700000 + ids[0] * 100 + i
            comfy.draw(prompt, seed, pic, painted=True)
        elif illustrated:
            panel(i, pic)
        else:
            art = frame(beats, i, ids, place)
            svg = f'<svg width="1440" height="2560" viewBox="0 0 432 768" xmlns="http://www.w3.org/2000/svg">{art}</svg>'
            pic.write_bytes(resvg_py.svg_to_bytes(svg_string=svg))
        frames = starts[i + 1] - starts[i]
        if frames < 1:
            raise SceneError("Could not separate spoken beats. Try another episode.")
        stage_of = i / max(1, len(beats) - 1)
        mood = "scary" if stage_of >= 0.8 else "tense" if stage_of >= 0.35 else "calm"
        # Cut to a tighter crop halfway through long beats, so the picture changes every few seconds.
        parts = [(pic, frames)]
        if paintings and frames > 135:
            closer = folder / f"scene{count+1:04}.png"
            punch_in(pic, closer, i)
            half = frames // 2
            parts = [(pic, half), (closer, frames - half)]
        offset_frame = starts[i]
        for image, length in parts:
            shots.append(
                dict(
                    narration=line,
                    picture=desc,
                    shot_type=name,
                    prompt=prompt,
                    image=str(image.relative_to(dest)),
                    start_frame=offset_frame,
                    frames=length,
                    seed=seed,
                    intensity=mood,
                )
            )
            offset_frame += length
            count += 1
    (dest / "storyboard.json").write_text(
        json.dumps(
            dict(
                model=(
                    "DreamShaper illustrated"
                    if paintings
                    else "Painted comic" if illustrated else "Original vector cartoon"
                ),
                fps=30,
                shots=shots,
                cast_ids=ids,
                location=place,
            )
        )
    )
    if paintings:
        return ["-framerate", "1", "-i", folder / "scene%04d.png"], camera(shots).replace(
            "flags=bicubic", "flags=lanczos"
        )
    motion = (
        camera(shots)
        .replace("scale=1728:3072:flags=bicubic,", "")
        .replace("1.13+", "1.09+")
        .replace("*0.14*", "*0.09*")
        .replace("noise=alls=4", "noise=alls=2")
    )
    return ["-framerate", "1", "-i", folder / "scene%04d.png"], motion


fridge = (
    room
    + rect(53, 152, 327, 530, "#81a1ae")
    + rect(67, 165, 299, 203, steel)
    + rect(89, 194, 256, 138, "#aed6e2")
    + rect(79, 418, 17, 135, black)
)
drawings["freezer"] = fridge + group(
    "translate(139 126) scale(.36)",
    path(gold, "M194 284H223V478H266V515H195Z")
    + dot(209, 279, 55, gold)
    + dot(209, 279, 22, black),
)
drawings["fridge"] = (
    fridge
    + rect(170, 79, 92, 73, steel)
    + dot(211, 115, 27, black)
    + dot(240, 97, 7, red)
)
drawings["note"] = fridge + group(
    "rotate(-8 203 322)",
    rect(96, 227, 229, 232, "#f5d7a4")
    + path(
        black,
        "M119 277H305M119 301H257M119 325H295M119 349H274M119 373H289M119 397H226",
        6,
    ),
)
drawings["self"] = room + zoom(face(False, True)) + rec

snow = "".join(
    f'<circle cx="{random.randrange(432)}" cy="{random.randrange(768)}" r="{random.randrange(1,4)}" fill="#eefaff" opacity=".72"/>'
    for _ in range(185)
)
stone = path("#526279", "M92 618V265Q94 158 218 160Q340 165 340 265V618Z") + path(
    "#b3d5da", "M83 242Q89 140 215 141Q335 143 349 231L267 212L231 228L186 205Z"
)
ground = path("#8caabe", "M0 525Q140 486 432 551V768H0Z")
cemetery = (
    sky
    + "".join(
        group(f"translate({x} {y}) scale({z})", stone)
        for x, y, z in [
            (-53, 182, 0.59),
            (81, 166, 0.46),
            (226, 152, 0.58),
            (100, 209, 0.65),
        ]
    )
    + ground
)
nine = (
    sky
    + stone
    + dot(210, 310, 54, black)
    + dot(210, 310, 26, steel)
    + path(black, "M239 300L264 303Q263 397 171 420L164 390Q235 364 239 300Z")
    + ground
)
bell = (
    path(
        gold, "M98 368Q149 331 143 264Q143 191 216 193Q289 191 289 264Q284 331 334 368Z"
    )
    + dot(216, 180, 18, gold)
    + path("#a6521a", "M258 235Q250 315 215 350H299L277 317Z", 1)
    + dot(216, 380, 19, gold)
    + rect(99, 356, 234, 19, gold)
)
cord = path("none", "M217 398Q190 455 226 576", 8)
book = room + group(
    "rotate(-8 216 340)",
    rect(57, 153, 314, 403, "#6c3429")
    + rect(74, 165, 286, 381, "#e6c48d")
    + "".join(
        path("none", f"M103 {i}l28 -6 31 9 42 -10 38 6 69 -5", 4)
        for i in range(211, 484, 37)
    )
    + path(red, "M101 505L145 495L166 506L205 492L274 500", 6),
)
spade = group(
    "rotate(18 216 390)",
    rect(204, 71, 25, 429, "#994e29")
    + path(steel, "M121 465H310L282 587L218 636L149 588Z"),
)
drawings.update(
    graves=cemetery + snow,
    nine=nine + snow,
    bell=cemetery + bell + cord + snow,
    rope=zoom(cemetery + bell + cord) + snow,
    logbook=book,
    glove=cemetery + spade + hand + snow,
)
drawings.update(
    guard=room + face(True) + phone,
    tears=room
    + face(True, True)
    + phone
    + path("#87c9d1", "M272 308L282 354L265 361Z", 1),
    signature=group("translate(-122 -426) scale(1.62)", book),
    taken=cemetery + face(True) + spade + hand + snow,
)


def sign(text, y, size=45):
    return f'<text x="216" y="{y}" text-anchor="middle" font-family="Arial" font-weight="bold" font-size="{size}" fill="#ffda83">{text}</text>'


desk = (
    room
    + rect(0, 467, 432, 301, "#563739")
    + rect(39, 437, 354, 42, "#a56545")
    + group("translate(83 290) scale(.55)", bell)
)
dial = (
    room
    + rect(49, 193, 334, 324, black)
    + "".join(dot(x, y, 16, steel) for x in (156, 218, 280) for y in (305, 359, 415))
    + path("#a13931", "M75 286V199Q216 124 357 199V286H284L276 243H156L149 286Z")
)
truck = (
    sky
    + ground
    + rect(40, 345, 350, 126, "#a92a23")
    + path("#b83828", "M196 348L209 245H298L353 348Z")
    + path(steel, "M216 329L226 258H286L321 329Z")
    + dot(109, 467, 48, black)
    + dot(322, 467, 48, black)
    + rain
)


def clockface(time):
    return room + rect(49, 230, 334, 202, black) + sign(time, 360, 88)


mirror = (
    room
    + rect(44, 90, 344, 558, steel)
    + rect(64, 111, 302, 516, "#8cb0be")
    + path("#c5d9da", "M70 224L193 117H263L70 308Z", 0)
    + '<ellipse cx="210" cy="305" rx="90" ry="64" fill="#d0ebeb" opacity=".65"/>'
)
birds = path(
    "#108cf3",
    "M94 236L173 300L216 216L248 250L302 265L235 277Q212 366 128 326L73 393L119 309Z",
)
poster = (
    room
    + rect(43, 114, 346, 473, "#643631")
    + sign("MISSING", 188, 47)
    + group("translate(79 120) scale(.63)", face())
    + rect(60, 503, 311, 64, black)
    + sign("CALL NOW", 546, 34)
    + group("translate(117 266) scale(.2)", birds)
    + group("translate(255 266) scale(.2)", birds)
)
drawings.update(
    desk=desk,
    hotel=sky
    + rect(53, 159, 326, 113, black)
    + sign("MOTEL", 233, 54)
    + rect(0, 431, 432, 248, steel)
    + rain,
    receiver=dial,
    clock=clockface("12:15"),
    clock2=clockface("12:30"),
    truck=truck,
    hall=stairs + girl,
    line=dial + path("none", "M136 475Q108 610 266 612L407 728M211 606L159 768", 12),
    office=door + rect(91, 199, 250, 99, black) + sign("MANAGER", 262, 37),
    poster=poster,
    mirror=mirror,
    earring=room + birds + dot(201, 206, 21, gold),
    letter=room
    + rect(51, 218, 330, 249, "#eac896")
    + path("none", "M53 223L221 370L378 222")
    + rect(290, 235, 70, 74, "#904ba8"),
    locker=room
    + "".join(
        rect(x, 149, 116, 473, steel) + rect(x + 17, 196, 82, 19, black)
        for x in (42, 158, 274)
    ),
    handprint=mirror
    + dot(213, 332, 40, "#52727e")
    + "".join(
        dot(x, y, 11, "#52727e")
        for x, y in [(162, 318), (177, 279), (206, 264), (231, 274), (253, 288)]
    ),
)
