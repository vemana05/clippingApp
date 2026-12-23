"""Each spoken beat is paired with a named drawing."""

EPISODES = {
    "The Service Elevator": [
        (
            "lift",
            "The elevator in my building has a button for the floor where you die.",
        ),
        ("panel", "Mine lit up last Tuesday. Seven."),
        ("woman", "I live on eight. So I did what any sane person would do."),
        ("stairs", "I took the stairs."),
        ("seven", "Halfway past the seventh floor, I heard the elevator ding."),
        ("open", "The doors slid open. Inside was a woman in a green sweater."),
        (
            "double",
            "My green sweater. Even the little burn hole on the left cuff was there.",
        ),
        ("panic", "She looked terrified. “Please,” she said. “Take the elevator.”"),
        ("stairs", "I backed up another step. “Why?”"),
        ("look", "She pointed past me, up the stairs."),
        ("shadow", "A man stood on the landing, holding a hammer."),
        ("close", "“Because,” she whispered, as the doors slid shut,"),
        ("panel", "“this is the sixth time you’ve tried the stairs.”"),
    ],
    "The Spare Key": [
        (
            "porch",
            "Every night at two, someone unlocked my front door, then locked it again.",
        ),
        ("lock", "Just two clicks. Never a footstep."),
        ("camera", "So I put a little camera above the porch light."),
        ("monitor", "At two the next morning, I watched the live feed from bed."),
        ("old", "It was my dad. Wearing that red shirt we buried him in."),
        ("key", "He took the spare key from under the mat."),
        (
            "phone",
            "I called my sister. She answered in a whisper. “Is he at your place too?”",
        ),
        ("old", "On the screen, Dad put his ear to the door."),
        ("panic", "My sister said, “Listen very carefully. Which click came first?”"),
        ("lock", "I heard the lock turn. Then something on my side turned it back."),
        ("fear", "For the first time in my life, I saw my father cry."),
        ("chain", "He was trying to lock it in."),
        ("hand", "Tonight it learned how to undo the chain."),
    ],
}


def render(title, beats, folder, log, shots=None):
    from . import generate

    return generate(
        dict(
            title=title,
            story=" ".join(line for _, line in beats),
            beats=beats,
            paintings=shots,
            voice="Onyx",
            level=2,
            style="mystery",
            source="original",
        ),
        folder,
        log,
    )


EPISODES["The Last Tenant"] = [
    (
        "freezer",
        "The woman who rented this apartment before me left a key in the freezer.",
    ),
    ("note", "It was taped to a note in my handwriting."),
    ("lock", "Whatever you hear, do not open the door for yourself."),
    ("phone", "I was halfway through reading it again when my phone rang."),
    ("monitor", "A woman asked, “Can you check the porch camera?”"),
    ("porch", "The porch was empty. Rain was blowing sideways under the light."),
    ("self", "Then I saw my own face, inches from the lens."),
    ("chain", "I slid the chain across. The woman on the phone started laughing."),
    ("camera", "“You really should check which camera you’re watching.”"),
    ("look", "I looked up."),
    ("fridge", "Above the fridge, a tiny red light blinked."),
    ("freezer", "On my screen, the other me put the key back in the freezer."),
    ("hand", "Then she reached past me and let herself out."),
]


def next_episode(folder, log):
    import json, secrets
    from .animate import MENU
    from difflib import SequenceMatcher
    from .storyboard import ask, schema, SceneError
    from .cartoon import drawings
    from .direction import LOCATIONS, COMMON, stage

    history = {}
    sequences = []
    for path in sorted(
        folder.parent.glob("*/story.json"), key=lambda p: p.stat().st_mtime
    ):
        if not path.with_name("story.mp4").exists():
            continue
        try:
            meta = json.loads(path.read_text())
            board = path.with_name("storyboard.json")
            if board.exists() and meta.get("source") == "original":
                sequences.append(
                    [
                        s.get("shot_type", s.get("picture"))
                        for s in json.loads(board.read_text())["shots"]
                    ]
                )
            if meta.get("title"):
                history[meta["title"].casefold()] = meta.get("script", "").casefold()
        except (OSError, ValueError):
            continue
    # Every new video is a second-person short in the reference structure (shorts.py).
    from .shorts import next_short

    return next_short(folder, log, history)
    for title, beats in EPISODES.items():
        if title.casefold() not in history:
            return render(title, beats, folder, log)
    log("Creating an original cartoon horror story")
    string = dict(type="string")
    locations = list(LOCATIONS)
    last = stage([(n, "") for n in sequences[-1]]) if sequences else None
    place = secrets.choice([x for x in locations if x != last])
    art_keys = (LOCATIONS[place] + " " + COMMON).split()
    shot = schema(
        dict(
            art=dict(type="string", enum=art_keys),
            line=string,
            actor=dict(type="string", enum=["none", "lead", "man", "guest", "pair"]),
            image=string,
            anim=dict(type="string", enum=list(MENU)),
        )
    )
    spec = schema(
        dict(
            title=string,
            opening_question=string,
            cause=string,
            final_consequence=string,
            scenes=dict(type="array", items=shot, minItems=13, maxItems=18),
        )
    )
    for attempt in range(3):
        log(
            f"Creating an original {place} story"
            if not attempt
            else "Creating a different story after quality checks"
        )
        theme = secrets.choice(
            [
                "a borrowed voice",
                "someone aging backwards",
                "a terrible bargain",
                "a future crime",
                "a family secret",
                "a missing hour",
                "a false memory",
                "an impossible recording",
                "a ritual with one rule",
                "a warning from a stranger",
            ]
        )
        secrets.SystemRandom().shuffle(art_keys)
        shot["properties"]["art"]["enum"] = art_keys
        story = ask(
            f"Set every scene in the same {place}. Only use these shot names: {', '.join(art_keys)}. "
            "Before drafting, decide exactly what caused the opening event, how it is proven, and who is affected. "
            "Make the answer explicit in the spoken story. Both clues must identify the same cause. "
            "The final scene shows what changed. No cryptic numbers, unexplained warnings or cliffhangers. "
            "Open with a location-specific shot and return to this location throughout. "
            "Write an original first-person English horror short for adults. Open with a startling specific contradiction in one short sentence. "
            "Make one ordinary detail of this place feel unsafe. The first clue could be a coincidence. "
            "When that detail returns, show that the threat has noticed her and is reacting to what she does. "
            "Give her a moment of apparent safety before revealing the cost of her choice. "
            "Use precise sounds and visible actions to build dread. Avoid gore and stock phrases like my blood ran cold. "
            "Give the narrator a goal. Plant two concrete clues. Let her test a theory, make a choice, "
            "and discover why both clues mattered. Resolve the opening question clearly using those clues. Reserve the final three scenes for the discovery, its concrete consequence and a short final line paying off the opening. Never end mid-action or introduce a new mystery at the end. "
            "One threat, one setting, no unrelated last-second monster, no vague warnings. "
            "Each beat should be a natural spoken thought of roughly 7 to 15 words. "
            "Use a female narrator, a clear sequence of clues and a last spoken line that changes their meaning. "
            "No explanations, labels or stage directions. Each line is one or two short spoken sentences. "
            "For each image write a concise eight-word visual description of the exact visible action or prop, without text. "
            "Actor lead is the narrator, man is an adult man, guest is a second woman, pair shows both women, none for scenery or objects. "
            "Choose one matching art key per line. Use at least eight different images. "
            "For each line also choose anim, the animation that shows exactly what that line describes, from animations. "
            "Only use creature animations (lurk, approach, reach, rise, stare) on lines where the threat is actually present. "
            "Only depict actions the provided shots can show. Avoid previous plots and titles.",
            dict(
                theme=theme,
                available_shots={k: SHOT_LABELS.get(k, k) for k in art_keys},
                animations=MENU,
                previous_titles=list(history)[-30:],
                avoid_openings=[t[:85] for t in list(history.values())[-10:]],
                inspiration=secrets.token_hex(4),
            ),
            spec,
            release=True,
        )
        title = story["title"].strip()
        beats = [(s["art"], s["line"].strip()) for s in story["scenes"]]
        text = " ".join(line for _, line in beats).casefold()
        if (
            not title
            or len(beats) < 10
            or not beats[-1][1].rstrip('”"’').endswith((".", "!", "?"))
            or beats[-1][1].endswith(("...", "…"))
            or title.casefold() in history
            or stage(beats) != place
            or sum(a in LOCATIONS[place].split() for a, _ in beats) < 4
            or len(set(a for a, _ in beats)) < 8
            or len(beats[0][1].split()) > 22
            or any(len(line.split()) > 30 for _, line in beats)
            or any(
                SequenceMatcher(None, [a for a, _ in beats], seq).ratio() > 0.72
                for seq in sequences
            )
            or any(
                SequenceMatcher(None, text[:85], old[:85]).ratio() > 0.68
                for old in history.values()
            )
            or any(a not in drawings or not line or "[[" in line for a, line in beats)
            or any(
                SequenceMatcher(None, text, old).ratio() > 0.74
                for old in history.values()
            )
        ):
            continue
        return render(title, beats, folder, log, story["scenes"])
    raise SceneError(
        "The writer repeated a story or too many images. Try Generate again."
    )


EPISODES["The Bell at Plot Nine"] = [
    ("bell", "On my first night at the cemetery, a bell rang under six feet of snow."),
    ("graves", "The old graves had safety bells. A cord ran down into each coffin."),
    ("rope", "If someone woke up after the burial, they could pull it."),
    ("logbook", "The night guard before me kept a book of every time one rang."),
    ("nine", "Always plot nine. Always the first snow of the year."),
    ("guard", "I called him. He said, “Whatever you do, don't dig.”"),
    ("bell", "Then the bell rang three times."),
    ("glove", "I tapped the frozen ground twice with my shovel."),
    ("nine", "Two rings came back."),
    ("phone", "I told him someone was alive down there. He started crying."),
    ("tears", "“I know,” he said. “My first winter, I dug him up.”"),
    ("graves", "“Then why is he still down there?”"),
    ("rope", "“He isn't. He made me put somebody else in his place.”"),
    ("logbook", "I flipped to the first page. A list of names. One for each winter."),
    ("signature", "At the bottom, in fresh ink, was mine."),
    ("taken", "Behind me, the old guard took the shovel out of my hands."),
]

EPISODES["The Wake-Up Call"] = [
    ("desk", "I got fired for saving a woman's life."),
    ("hotel", "I worked nights at a motel beside the interstate."),
    (
        "phone",
        "At midnight, a guest asked me for a wake-up call every fifteen minutes.",
    ),
    ("desk", "I laughed. “Big day tomorrow?”"),
    ("receiver", "She said, “If a man answers, tell him his truck's being towed.”"),
    ("clock", "At twelve fifteen, she picked up on the first ring."),
    ("clock2", "At twelve thirty, a man answered."),
    ("phone", "I gave him the message. He hung up."),
    ("truck", "Through the lobby window, I watched him sprint to a red pickup."),
    ("hall", "A woman in bare feet came running down the hall."),
    ("panic", "“Please,” she said. “He took my keys. Call the police.”"),
    ("desk", "I reached for the phone. She grabbed my wrist."),
    (
        "receiver",
        "“Use your cell. Last time I called from the room, he came back and broke my jaw.”",
    ),
    (
        "line",
        "I followed the cord from the switchboard. Someone had spliced in a second line.",
    ),
    ("office", "It went straight into the manager's office."),
    ("truck", "The next morning my boss pulled up in a red pickup."),
    ("note", "He handed me my last paycheck without saying a word."),
]
EPISODES["The Missing Poster"] = [
    (
        "poster",
        "A woman missing for three years was wearing the earrings I lost this morning.",
    ),
    ("earring", "Two little blue birds. My sister made them. One had a chipped wing."),
    (
        "locker",
        "I left them on the sink at the gym. Ten minutes later, they were gone.",
    ),
    (
        "poster",
        "That evening, a man came in to put up a poster. I recognized the chip.",
    ),
    ("desk", "I asked him when he'd taken the picture of his wife."),
    ("guard", "“I didn't. Every Friday, whoever took her sends me a new one.”"),
    (
        "letter",
        "He showed me the envelope. A little purple stamp in the corner caught my eye.",
    ),
    ("stamp", "It was the return stamp we kept under the front desk."),
    ("phone", "I called the police. He ran to the locker room, shouting her name."),
    (
        "mirror",
        "The mirror above the sink fogged up. Just a little circle, at mouth height.",
    ),
    ("handprint", "Five fingertips appeared in the mist."),
    ("panic", "I pressed my palm against them. My side of the glass was dry."),
    (
        "rescue",
        "The police pulled the mirror off the wall. His wife was alive in a narrow room behind it.",
    ),
    ("room", "They found a camera, a stack of envelopes, and a box of lost jewelry."),
    ("survivor", "At the hospital, I asked her how she got my earrings."),
    ("earring", "“He let me pick something to wear for every picture,” she said."),
    ("proof", "“I always picked something somebody would come looking for.”"),
]

EPISODES["Mile Twelve"] = [
    (
        "cross",
        "I put flowers where my sister died. By morning, somebody had moved them.",
    ),
    ("bend", "Three years ago, her car went through the guardrail at mile twelve."),
    ("river", "The river took the car. We never found her."),
    (
        "bunch",
        "Every Sunday, my flowers ended up half a mile back, beside a storm drain.",
    ),
    ("tape", "So I hid a trail camera in the pines."),
    ("pickup", "That night, in the pouring rain, a tow truck stopped at the cross."),
    ("driver", "The driver was my father."),
    ("walk", "I watched him carry the flowers back up the road."),
    (
        "drain",
        "He knelt beside the grate and said, “She still thinks you were driving.”",
    ),
    ("radio", "I took the recording to the police."),
    (
        "search",
        "They dug up the shoulder beside the drain. That's where they found my sister.",
    ),
    (
        "glass",
        "Buried with her was a piece of amber plastic. Part of a broken turn signal.",
    ),
    ("lamp", "It fit the hole in Dad's old tow truck."),
    (
        "emptycar",
        "He finally admitted he'd hit her walking home. He'd pushed her empty car into the river.",
    ),
    ("two", "Last Sunday, I put the flowers beside the drain myself."),
    ("night", "On Monday, for the first time in three years, they were still there."),
]

SHOT_LABELS = {
    "open": "woman inside elevator",
    "close": "elevator closing",
    "double": "woman with burn hole on sleeve",
    "seven": "landing on floor seven",
    "shadow": "silhouette holding hammer",
    "panel": "illuminated seven button",
    "glove": "shovel in snow",
    "taken": "old man with shovel",
    "nine": "grave marker nine",
    "tears": "man crying on phone",
    "guard": "man speaking on phone",
    "phone": "female narrator using phone",
    "look": "woman pointing",
    "signature": "last entry in a book",
    "poster": "missing woman poster",
    "letter": "stamped envelope",
    "hall": "frightened guest in hallway",
    "monitor": "empty porch on camera",
    "self": "woman on camera",
    "fear": "terrified man on camera",
    "line": "wiretap",
    "clock": "12:15",
    "clock2": "12:30",
    "office": "manager door",
    "old": "man on security camera",
    "panic": "frightened woman",
    "hand": "hand undoing chain",
    "fridge": "camera above fridge",
    "freezer": "key inside freezer",
    "receiver": "guest on phone",
    "truck": "red pickup in motel parking lot",
    "hotel": "motel sign at night",
    "lift": "elevator doors",
}

from .cinema import BEATS, TITLE

EPISODES[TITLE] = BEATS
