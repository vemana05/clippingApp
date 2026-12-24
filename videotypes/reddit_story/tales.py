"""Horror shorts with many different structures.

shorts.py always tells the same sixteen beats. A tale is a free list of scenes instead: each
scene is one spoken line plus one drawing from SHOTS, in any order. FORMATS are different ways
to tell a story; the writer never uses the same one twice in a row, and check() refuses a story
that looks too much like recent ones or that would be dull to watch.

Drawn by horror-kit/src/quill/story (composition "QuillStory"). SHOTS must match taleShot() there.
"""

import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
from difflib import SequenceMatcher
from pathlib import Path

# name: (what the picture shows, sound effects as (where in the line, effect, loudness))
SHOTS = {
    "parent_talks": ("the parent in the kitchen, talking to you with one finger up", []),
    "parent_asleep": ("the parent asleep in the armchair while you shake them", [(0.1, "breath", 0.5)]),
    "parent_worried": ("the parent's scared face, close", [(0.1, "heart", 0.8)]),
    "parent_sits": ("the parent sitting in the chair by your bed at night, calm, smiling, not blinking", [(0.3, "creak", 0.4)]),
    "parent_grabs": ("the parent's hand suddenly grabbing your wrist", [(0.0, "whoosh", 0.8), (0.04, "thump", 1.2)]),
    "parent_hush": ("the parent's hand covering your mouth", [(0.02, "whoosh", 0.6), (0.05, "thump", 0.7), (0.3, "heart", 0.9)]),
    "parent_wrong": ("the parent's face snapping into black eyes and a huge toothy grin", [(0.25, "sting", 1.1), (0.27, "rumble", 0.9)]),
    "empty_chair": ("the armchair, empty, then a hand creeping onto its arm", [(0.5, "creak", 0.8), (0.55, "rumble", 0.7)]),
    "note": ("a handwritten note you are holding (text = its exact words, under 9 words)", [(0.02, "paper", 0.9)]),
    "clock": ("a red digital alarm clock (text = the time, like 3:07)", [(i / 8, "tick", 0.9) for i in range(8)]),
    "phone_text": ("your phone showing one text message (text = 'Name: message', message under 10 words)", [(0.05, "tap", 0.7), (0.1, "metal", 0.5)]),
    "phone_call": ("your phone ringing (text = the caller's name)", [(0.0, "phone", 0.9)]),
    "bedroom": ("your dark bedroom, seen from bed; the lamp flickers (text = 'parent' if the parent is sitting in the chair)", [(0.45, "creak", 0.6)]),
    "hide": ("you pulling the blanket up; shadows of feet appear under the door (text = 'parent' to show the parent smiling in the chair instead)", [(0.05, "whoosh", 0.4), (0.4, "heart", 1.0)]),
    "door_closed": ("your closed bedroom door; the knob twitches once", [(0.45, "rattle", 0.7)]),
    "door_feet": ("shadows of two feet stopping under the door", [(0.1, "step", 1.0), (0.35, "step", 1.1), (0.6, "creak", 0.6)]),
    "door_knock": ("the door shaking as something knocks", [(0.12, "knock", 1.0), (0.2, "knock", 1.0), (0.34, "knock", 1.2)]),
    "door_scratch": ("claw marks tearing down the door", [(0.1, "wood", 1.0), (0.3, "wood", 1.0), (0.5, "wood", 1.1)]),
    "door_knob": ("the doorknob, very close, turning by itself", [(0.05, "rattle", 1.0), (0.55, "rattle", 0.9)]),
    "door_opens": ("the monster stepping through the door", [(0.0, "creak", 1.0), (0.45, "sting", 0.8), (0.5, "growl", 0.7)]),
    "window_far": ("a small dark figure outside the window", [(0.3, "breath", 0.6), (0.4, "rumble", 0.5)]),
    "window_near": ("the dark figure right against the glass, tapping", [(0.1, "tap", 1.1), (0.34, "tap", 1.1), (0.56, "tap", 1.2)]),
    "window_opens": ("the window sliding up and the monster climbing in", [(0.0, "wood", 0.9), (0.3, "creak", 0.8), (0.5, "growl", 0.8)]),
    "stairs_empty": ("the dark staircase; the light cuts out for a moment", [(0.2, "creak", 0.9), (0.5, "creak", 0.9)]),
    "stairs_monster": ("the monster's dark shape on the stairs", [(0.05, "creak", 1.0), (0.3, "step", 1.1), (0.6, "step", 1.2)]),
    "hallway_empty": ("a long hallway with a flickering light", [(0.1, "metal", 0.4), (0.45, "creak", 0.8)]),
    "hallway_monster": ("the monster in the hallway, closer every time the light flickers", [(0.25, "step", 1.1), (0.5, "step", 1.2), (0.75, "sting", 0.9)]),
    "closet_shut": ("your closet doors, moving a little", [(0.45, "creak", 1.0)]),
    "closet_eyes": ("the closet doors opening on the monster's face", [(0.4, "creak", 1.0), (0.46, "sting", 0.9)]),
    "under_bed": ("the dark space under your bed; two eyes blink", [(0.45, "breath", 0.9)]),
    "under_bed_eyes": ("the monster under the bed, reaching out", [(0.4, "hiss", 0.9), (0.46, "sting", 0.9)]),
    "mirror": ("your reflection in the bathroom mirror, a dark shape behind you (text = words written in the fog, or empty)", [(0.1, "water", 0.7), (0.45, "rumble", 0.7)]),
    "mirror_wrong": ("your own reflection grinning with black eyes", [(0.44, "sting", 1.1)]),
    "drawing": ("a little kid's crayon drawing where a tall figure appears beside the family (text = the caption on it, under 5 words)", [(0.02, "paper", 0.9), (0.35, "wood", 0.5)]),
    "camera_empty": ("green night-vision camera of the bedroom, the door opening (text = camera label, like Baby cam)", [(0.0, "metal", 0.6), (0.5, "creak", 0.8)]),
    "camera_monster": ("the camera picture; the monster jumps from the doorway to right in front of the lens (text = camera label)", [(0.0, "metal", 0.6), (0.44, "sting", 1.1)]),
    "outside": ("your house from the street at night; a shape steps into the lit window", [(0.05, "breath", 0.5), (0.45, "rumble", 0.8)]),
    "outside_monster": ("the monster standing in your front yard", [(0.3, "growl", 0.7), (0.45, "rumble", 0.8)]),
    "count": ("chalk writing on a wall (text = 'Night 2', 'Rule 3', 'Nine... ten...')", [(0.05, "wood", 0.8), (0.2, "wood", 0.8), (0.35, "wood", 0.8)]),
    "monster_polite": ("the monster sitting at your kitchen table, smiling and waving", [(0.1, "metal", 0.6), (0.45, "creak", 0.6)]),
    "monster_leans": ("the monster's huge face leaning in next to yours", [(0.1, "hiss", 0.8), (0.25, "growl", 0.6), (0.65, "heart", 0.8)]),
    "monster_face": ("the monster's face filling the screen", [(0.02, "sting", 1.2), (0.05, "rumble", 1.0)]),
}
MONSTER_SHOTS = {k for k in SHOTS if "monster" in k or k in ("parent_wrong", "door_opens", "window_near", "window_opens", "closet_eyes", "under_bed_eyes", "mirror_wrong")}
SCARES = MONSTER_SHOTS - {"monster_polite", "window_near"}
NEEDS_TEXT = {"note", "clock", "phone_text", "phone_call", "drawing", "count"}
# copy = the monster using the parent's voice; learning = the monster still getting that voice wrong;
# buried = the real parent, muffled, behind a wall or under a floor
VOICES = ("parent", "monster", "kid", "copy", "learning", "buried")

MONSTERS = {
    "stranger": "a brand-new monster in human clothes; it gets its own design for every story",
    "double": "an exact copy of the parent",
    "scarecrow": "a living scarecrow with button eyes and a stitched mouth",
    "hollow": "the Hollow Man: tall, black coat, a smooth pale face that splits down the middle",
    "llorona": "La Llorona, the weeping woman in a wet white veil",
    "rougarou": "the Rougarou, a man with a wolf's head",
}
PARENTS = ("mom", "dad", "grandpa", "grandma")

FORMATS = {
    "visitor": "Dark comedy, almost all dialogue. A polite monster is a guest, helper or relative. The adult sees nothing wrong. Every line makes it worse, with a straight face. Ends on a threat said nicely.",
    "nights": "Three nights. Each starts with a count shot ('Night 1'). The same small thing happens each night, one step worse. The third night explains why it was happening.",
    "texts": "Told through your phone. Someone is texting or calling, and what they say can't be true about where they are. The last message flips who is really in the house.",
    "rules": "A numbered list of strange house rules (count shots: 'Rule 1'...). The first ones sound silly. You follow them, then one gets broken by accident, and you learn what it was for.",
    "legend": "A local legend, told like advice: what it is, the one weakness people know, and then the night you needed it. The weakness works, but not the way you thought.",
    "imposter": "Somebody in the house isn't who they look like. There are two of them, or one detail is wrong. You test them. You pick the wrong one.",
    "drawing": "A little brother's or sister's drawings or imaginary friend. Each drawing shows something that hasn't happened yet, or somebody only they can see.",
    "camera": "Watching a baby monitor or bedroom camera. What's on the screen doesn't match the room. The twist is about which one is live, or who is watching.",
    "game": "A children's game (hide and seek, counting, knock knock, freeze). Something else is playing, and it knows the rules better than you.",
    "bargain": "You trade something small for something you want. It keeps its word exactly. The price is in the wording.",
    "mirror": "Reflections, photos or shadows that are a little late, or a little early. It wants to swap.",
}

# No format at all: the writer invents how the story is built as well as what happens. Every other new video uses it.
OPEN = "open"
OPEN_BRIEF = ("None. Invent the structure yourself. Do not use any of these known shapes:\n" + "\n".join(f"- {v}" for v in FORMATS.values())
              + "\nDecide who is telling it, to whom, and in what order, then write one sentence describing that shape in 'shape'. "
              "It must be a shape a viewer hasn't seen in these videos before, and still be easy to follow by ear.")
MOVES = ["told backwards", "a letter to the next person", "step by step instructions", "one conversation, no narrator", "the thing itself tells it", "only questions",
         "one minute, told second by second", "the same moment seen three times", "a lost-and-found list", "a bedtime story that goes off script", "an apology",
         "a voicemail left too late", "a tour of the house", "a school show-and-tell", "a lullaby explained line by line", "things I am no longer allowed to do",
         "a birthday, one year at a time", "someone correcting the narrator", "a promise read out loud", "a goodbye that keeps not ending"]

# Mixed into the writer's request so two stories in one format still start far apart.
SPARKS = dict(
    place=["a rented beach house", "a new apartment", "grandma's farmhouse", "a snowed-in cabin", "a house with one locked room", "the top bunk", "a motel on a road trip", "a house next to a cornfield", "a basement bedroom", "a very quiet new street"],
    object=["a spare key", "a music box", "a missing tooth", "a birthday cake", "a jar of buttons", "an old doorbell", "a school photo", "a night light", "a coat on a hook", "a lost cat collar", "a tape recorder", "a chair that moves", "a glass of water", "a library book"],
    feeling=["someone being far too polite", "being counted", "an adult who is lying to protect you", "something that copies you", "a promise you forgot", "a sound that stops when you listen", "being the last to know", "a favor you can't take back"],
    ending=["you were the thing it was warning them about", "the safe place was the trap", "it was helping you all along, until now", "the wrong person got locked out", "it only needed you to say yes", "the first line meant something else", "there was one more than you counted"],
)


def _t(title, fmt, who, monster, time, a, b, *scenes):
    return dict(title=title, format=fmt, who=who, creature=monster, time=time, card_a=a, card_b=b,
                scenes=[dict(shot=s[0], line=s[1], text=s[2] if len(s) > 2 else "", voice=s[3] if len(s) > 3 else "") for s in scenes])


# One finished story per format: they show the writer the level to reach, and they are used when no writer is available.
TALES = [
    _t("It Practices at Night", "imposter", "mom", "double", "2:11", "Say goodnight", "Stay quiet",
       ("bedroom", "Something under my floor is learning to talk like my mom."),
       ("clock", "It practices at 2:11, when it thinks I'm asleep.", "2:11"),
       ("under_bed", "“Good. Night. Sweet. Hard.”", "", "learning"),
       ("hallway_empty", "The first week, it got the words wrong."),
       ("parent_talks", "“It's just the pipes, sweetheart,” says Mom.", "", "parent"),
       ("hide", "The second week, the words were right. But it breathed in while it talked."),
       ("under_bed", "“Goodnight, sweetheart. Goodnight, sweetheart. Goodnight, sweetheart.”", "", "copy"),
       ("count", "Last night, it was perfect.", "Night 15"),
       ("stairs_empty", "Tonight, the floor is quiet. It doesn't need to practice anymore."),
       ("door_knob", "My doorknob turns. It's only Mom, coming to tuck me in."),
       ("parent_sits", "“Goodnight, sweetheart,” she says. She says it just right.", "", "copy"),
       ("hide", "Then, under the floor, somebody starts to cry.", "parent"),
       ("under_bed", "“Baby? It's me. It's really me. Don't let her touch you.”", "", "buried"),
       ("parent_sits", "Mom doesn't look down. She breathes in, and she keeps talking."),
       ("parent_wrong", "“Don't listen, sweetheart. It's only practicing.”", "", "copy"),
       ("monster_face", "“Now say goodnight. Slowly. I'm still learning yours.”", "", "monster")),
    _t("The Exchange Student", "visitor", "mom", "stranger", "6:30", "Eat dinner", "Leave the table",
       ("parent_talks", "“We're hosting an exchange student! Be nice, he's come a very long way.”", "", "parent"),
       ("door_opens", "He has to fold himself in half to fit through the door."),
       ("monster_polite", "“Thank you for having me. Which one of you is the small one?”", "", "monster"),
       ("parent_worried", "“That's him,” says Mom. “He's shy.”", "", "parent"),
       ("phone_text", "I text Mom under the table. She's sitting right next to me.", "Mom: Don't stare. It's cultural."),
       ("monster_polite", "“In my country, we eat with the family. Then we eat the family's food.”", "", "monster"),
       ("parent_talks", "“Isn't that lovely? He's so well-spoken.”", "", "parent"),
       ("bedroom", "That night I ask Mom which country he's from."),
       ("note", "She shows me his form. Under country, he wrote one word.", "Under."),
       ("under_bed", "Then something under my bed clears its throat."),
       ("under_bed_eyes", "“Sorry. Force of habit.”", "", "monster"),
       ("parent_talks", "“Oh good, you two are sharing! He's staying until you're finished.”", "", "parent"),
       ("bedroom", "“Until I'm finished with what?”", "", "kid"),
       ("monster_leans", "“She said it perfectly well.”", "", "monster")),
    _t("The Chair Moves Closer", "nights", "dad", "hollow", "3:00", "Sit in it", "Burn it",
       ("count", "The first night, the chair was by the window.", "Night 1"),
       ("bedroom", "I figured Dad left it there. I went to sleep."),
       ("count", "The second night, it was by the closet. Facing me.", "Night 2"),
       ("parent_worried", "“I never touched your chair,” says Dad. “I thought you were moving it.”", "", "parent"),
       ("closet_shut", "So I put it in the closet and jammed the doors shut."),
       ("clock", "At three in the morning, I hear wood sliding on wood.", "3:00"),
       ("count", "The third night, the chair is right beside my bed.", "Night 3"),
       ("under_bed", "But this time, there are scratches under it. Going away from the closet."),
       ("hide", "The chair was never coming to get me."),
       ("parent_grabs", "Dad grabs my arm. “Buddy, who told you to lock it out of the closet?”", "", "parent"),
       ("closet_shut", "Every night, it was moving to stay between me and those doors."),
       ("closet_eyes", "And I just let the other thing out."),
       ("hallway_monster", "It takes its time. It has waited three nights."),
       ("monster_face", "“Is this seat taken?”", "", "monster")),
    _t("Texts From Downstairs", "texts", "mom", "double", "11:42", "Text back", "Look behind you",
       ("phone_text", "At 11:42, Mom texts me from downstairs.", "Mom: Dinner's ready. Come down."),
       ("clock", "We ate dinner five hours ago.", "11:42"),
       ("stairs_empty", "I go to the top of the stairs. All the lights are off."),
       ("phone_text", "My phone buzzes again.", "Mom: Don't go down there. I heard it too."),
       ("parent_grabs", "Mom pulls me into her room and locks the door."),
       ("parent_hush", "“It took my phone,” she whispers. “Don't answer it.”", "", "parent"),
       ("stairs_monster", "Footsteps come up the stairs. Whatever it is, it walks like her."),
       ("door_knock", "“Honey, it's Mom. Why is the door locked?”", "", "parent"),
       ("phone_call", "My phone lights up. I hear it ringing on the other side of the door.", "Mom"),
       ("hide", "If Mom's phone is out there, then how did the second text come from her?"),
       ("phone_text", "One more message. This one is slow, like she's crying.", "Mom: Baby, I live alone in that room."),
       ("parent_worried", "The woman holding my hand looks down at my screen."),
       ("parent_wrong", "“You weren't supposed to read that one.”", "", "copy")),
    _t("House Rules for the Weekend", "rules", "grandma", "stranger", "9:00", "Apologize", "Keep counting",
       ("parent_talks", "Grandma has four rules when I stay for the weekend.", "", ""),
       ("count", "Say goodnight to every room. Even the empty ones.", "Rule 1"),
       ("hallway_empty", "“Goodnight, kitchen. Goodnight, hall.” I feel stupid.", "", "kid"),
       ("count", "Set one extra plate. Never ask who for.", "Rule 2"),
       ("monster_polite", "In the morning the plate is always clean. So is the chair."),
       ("count", "If you hear humming, hum along until it stops.", "Rule 3"),
       ("stairs_monster", "It stops right behind me. I hum louder. It goes away happy."),
       ("count", "And never, ever count the people in the house.", "Rule 4"),
       ("parent_asleep", "Saturday night, Grandma's asleep and I can't sleep."),
       ("bedroom", "So I count sheep. Then doors. Then, without thinking, us."),
       ("count", "Me. Grandma. That's one. That's two.", "One... two..."),
       ("door_opens", "“Three,” somebody says, so relieved.", "", "monster"),
       ("parent_worried", "“Oh, sweetheart,” says Grandma. “Now it has to be one of the family.”", "", "parent"),
       ("monster_leans", "“Which one of us should leave?”", "", "monster")),
    _t("The Scarecrow Counts Birds", "legend", "grandpa", "scarecrow", "5:15", "Stay still", "Fly away",
       ("outside_monster", "Where Grandpa lives, they never take the scarecrow down in winter."),
       ("parent_talks", "“It only wants birds,” he says. “So don't act like one.”", "", "parent"),
       ("note", "Everybody out there knows the three things birds do.", "Don't whistle. Don't run. Don't flap."),
       ("window_far", "At dusk I see it out in the corn, one row closer than before."),
       ("hallway_empty", "I walk, slowly, all the way to my room. I don't whistle."),
       ("window_near", "It taps the glass with a finger made of straw."),
       ("hide", "I hold so still I can hear my own heart."),
       ("window_opens", "The window slides up. It leans in and looks at me for a long time."),
       ("monster_leans", "“Not a bird,” it says. It sounds disappointed.", "", "monster"),
       ("outside", "In the morning it's back on its pole. I did it. I beat it."),
       ("parent_worried", "Grandpa goes white. “It spoke to you? It answered?”", "", "parent"),
       ("drawing", "He shows me what the last kid drew, before he left.", "not a bird. a helper."),
       ("outside_monster", "There's a second pole in the field now. It's exactly my height."),
       ("monster_face", "“Arms out, please.”", "", "monster")),
    _t("Two Moms", "imposter", "mom", "double", "2:20", "Pick the left one", "Pick neither",
       ("parent_talks", "Mom tells me goodnight from the kitchen.", "", ""),
       ("hallway_empty", "Then I walk down the hall, and Mom comes out of the bathroom."),
       ("parent_worried", "“Baby. Who were you just talking to?”", "", "parent"),
       ("door_knock", "“Sweetie? Who's in there with you?” calls Mom, from the kitchen.", "", "copy"),
       ("parent_grabs", "She squeezes my hand. “Ask it something only I would know.”", "", "parent"),
       ("door_closed", "“What did you sing when I was little?” I shout.", "", "kid"),
       ("door_feet", "The one outside starts singing. Every word is right."),
       ("parent_hush", "“It listens at night,” whispers the one beside me. “It knows them all.”", "", "parent"),
       ("mirror", "So I look in the mirror, at the hand that's holding mine.", ""),
       ("hide", "I count her fingers. Then I count them again."),
       ("door_knob", "“I'm coming in,” cries the Mom outside. “Let go of him!”", "", "parent"),
       ("bedroom", "The hand holding mine has one too many."),
       ("parent_wrong", "“I was so close this time.”", "", "copy")),
    _t("Mr. Long", "drawing", "dad", "stranger", "8:10", "Tear it up", "Draw a door",
       ("drawing", "My little sister draws our family every single day.", "me and Mr. Long"),
       ("parent_talks", "“That's just her imaginary friend,” says Dad.", "", "parent"),
       ("bedroom", "I ask her where Mr. Long sleeps. She points at my room."),
       ("drawing", "The next day, he's drawn standing next to my bed.", "Tuesday"),
       ("under_bed", "That was Tuesday. On Tuesday I heard somebody breathing."),
       ("parent_worried", "I show Dad. He counts the drawings. There's one for every night.", "", ""),
       ("drawing", "In tonight's drawing, my bed is empty.", "Friday"),
       ("hide", "So I don't sleep in it. I hide in her room instead."),
       ("closet_shut", "I climb into her closet and pull the doors shut."),
       ("phone_text", "My phone buzzes. Dad found one more, under her pillow.", "Dad: Get out of the closet"),
       ("drawing", "It's a drawing of two people, folded up very small.", "best hiding spot"),
       ("closet_eyes", "“She draws so well,” says somebody behind me.", "", "monster"),
       ("monster_face", "“I just tell her what comes next.”", "", "monster")),
    _t("The Baby Monitor Is Live", "camera", "mom", "hollow", "1:33", "Turn it off", "Wave back",
       ("camera_empty", "I'm babysitting, watching my brother sleep on the baby cam.", "Baby cam"),
       ("clock", "At 1:33, the door on the screen swings open.", "1:33"),
       ("hallway_empty", "I run down the hall. His door is closed. It never moved."),
       ("phone_call", "I call Mom. “Honey, that camera has a delay,” she says.", "Mom", "parent"),
       ("bedroom", "“How long of a delay?”", "", "kid"),
       ("parent_worried", "“That's the strange part. It runs a minute fast.”", "", "parent"),
       ("camera_monster", "On the screen, something bends down and looks into the lens.", "Baby cam"),
       ("door_closed", "One minute fast. I'm standing in his room. I've got one minute."),
       ("hide", "I grab my brother and hold the door shut with my foot."),
       ("camera_empty", "The screen changes. Now it shows the hallway. It shows me running.", "Hall cam"),
       ("phone_text", "We don't have a hall camera.", "Mom: We only ever bought one"),
       ("door_knob", "Forty seconds. The knob starts to turn."),
       ("camera_monster", "I look at the screen to see what happens next. It's looking at me.", "Hall cam"),
       ("door_opens", "“You could have used that minute.”", "", "monster")),
    _t("Hide and Seek After Dark", "game", "grandpa", "stranger", "8:45", "Come out", "Stay hidden",
       ("count", "We play hide and seek at Grandpa's. I'm the best at it.", "One... two..."),
       ("closet_shut", "I hide in the big closet. Nobody ever checks the big closet."),
       ("hallway_empty", "I hear Grandpa counting, slow and cheerful, down the hall."),
       ("count", "He gets to twenty. Then he keeps going.", "Twenty one..."),
       ("phone_text", "My cousin texts me from her hiding spot.", "Ava: Grandpa went to the store"),
       ("door_feet", "The counting stops right outside the closet."),
       ("hide", "“Ready or not,” it says, in no voice I know.", "", "monster"),
       ("hallway_monster", "It checks behind the curtains. It checks the bath. It's having fun."),
       ("phone_text", "Ava texts again.", "Ava: It found me. It's nice. Come out"),
       ("under_bed", "Ava can't spell nice. She's five. She doesn't own a phone."),
       ("closet_shut", "I stay quiet for an hour. Finally, I hear it sigh."),
       ("bedroom", "“I give up,” it calls. “You win. Now it's my turn to hide.”", "", "monster"),
       ("stairs_empty", "That was six years ago. I've never found it."),
       ("under_bed_eyes", "“Warmer.”", "", "monster")),
    _t("The Tooth Price", "bargain", "grandma", "stranger", "12:12", "Take the deal", "Swallow it",
       ("bedroom", "I lost a tooth and wrote the tooth fairy a rude note."),
       ("note", "I wanted more than a dollar.", "I want a hundred dollars."),
       ("clock", "At 12:12, somebody coughs politely.", "12:12"),
       ("monster_polite", "“A hundred is fine. It's five dollars a tooth.”", "", "monster"),
       ("bedroom", "I did the math. That's twenty teeth. I said deal, because I was seven."),
       ("parent_talks", "“You shook hands with it?” says Grandma, very quietly.", "", "parent"),
       ("mirror", "Every morning I count them in the mirror. They're all still there.", ""),
       ("parent_worried", "“It said twenty teeth,” says Grandma. “Did it say whose?”", "", "parent"),
       ("phone_call", "That's when my aunt calls, crying, about the new baby.", "Aunt Jo"),
       ("hallway_empty", "I run to the hall and I yell that I want to cancel."),
       ("hallway_monster", "“Of course,” it says. “There's only a small fee.”", "", "monster"),
       ("parent_hush", "Grandma steps in front of me. She smiles, so it can see."),
       ("drawing", "I'm nine now. Grandma eats soup. She says it was a bargain.", "Grandma and me"),
       ("monster_leans", "“And how are your grown-up ones coming in?”", "", "monster")),
    _t("The Boy Who Blinks Late", "mirror", "dad", "llorona", "7:05", "Blink first", "Cover the mirror",
       ("mirror", "My reflection blinks half a second after I do.", ""),
       ("parent_talks", "“Old mirror,” says Dad. “Came with the house. Leave it alone.”", "", "parent"),
       ("mirror", "On Monday I raise my hand. He raises his. He's getting slower.", ""),
       ("clock", "On Tuesday it takes him a whole second.", "7:05"),
       ("mirror", "On Wednesday he writes something before I even move.", "stop teaching her"),
       ("parent_worried", "I ask Dad who lived here before us. He turns the tap off.", "", ""),
       ("phone_text", "He texts me instead of saying it out loud.", "Dad: A mother. She lost her son here."),
       ("mirror", "So the boy was never late. He was moving wrong on purpose.", ""),
       ("hallway_empty", "He didn't want somebody to learn how I move."),
       ("mirror_wrong", "On Thursday, my reflection is perfect. Not even a little late."),
       ("parent_hush", "Dad covers my eyes. “Don't let her see you blink.”", "", "parent"),
       ("door_opens", "But I already hear wet feet on the bathroom floor."),
       ("monster_face", "“There's my boy.”", "", "monster")),
]
TALES.append(dict(
    _t("For the Next Kid", OPEN, "mom", "double", "3:33", "Say no", "Say you love it",
       ("note", "Whoever gets this room next, read this before dark.", "For the next kid"),
       ("closet_shut", "The closet is fine. It's just a closet."),
       ("under_bed", "Under the bed is fine too. I checked, for both of us."),
       ("hallway_empty", "You'll hear walking at night. That's only the house. Let it walk."),
       ("window_far", "The man outside can't get in. He isn't trying to hurt you."),
       ("drawing", "I drew every kid who ever had this room. Count us.", "all of us"),
       ("parent_asleep", "Now go and look at your mom while she's asleep."),
       ("bedroom", "Did she find this house? Or did she say it was a surprise?"),
       ("clock", "At 3:33, she'll come in and ask you one question.", "3:33"),
       ("door_knob", "Whatever she asks, say no."),
       ("window_near", "If you say no, he can open the window. He's my dad. My real one."),
       ("parent_sits", "“So, do you love your new room?”", "", "copy"),
       ("hide", "You have about four seconds.", "parent"),
       ("parent_wrong", "“We can always make it smaller.”", "", "copy")),
    shape="A letter left in a bedroom, telling the next child which things in the house are safe, until the only one left is their mother."))


# ---------------------------------------------------------------- plugging into the video pipeline

def is_tale(story):
    return bool(story.get("scenes"))


def finish(tale):
    """Fill in what the rest of the app expects."""
    t = json.loads(json.dumps(tale))
    for n, sc in enumerate(t["scenes"]):
        sc["id"] = f"s{n + 1:02}_{sc['shot']}" if not sc.get("id") else sc["id"]
        sc["line"] = " ".join(sc["line"].split())
        sc.setdefault("text", "")
        sc.setdefault("voice", "")
    t["lines"] = [sc["line"] for sc in t["scenes"]]
    t.setdefault("entry", "door")
    t.setdefault("twist", "")
    last = t["scenes"][-1]["id"]
    # A held breath of silence before the final line.
    held = t["scenes"][-2]["id"]
    t["pauses"] = {sc["id"]: 2.45 if sc["id"] == last else 1.3 if sc["id"] == held else 0.85 if sc["shot"] in SCARES else 0.35 if sc["voice"] else 0.6 for sc in t["scenes"]}
    return t


def order(story):
    return [sc["id"] for sc in story["scenes"]]


def scene(story, role):
    return next(sc for sc in story["scenes"] if sc["id"] == role)


def shown(story, role):
    """The drawing a scene uses, after any edit."""
    return ((story.get("edits") or {}).get(role) or {}).get("shot") or scene(story, role)["shot"]


def sounds(story, role):
    return list(SHOTS[shown(story, role)][1])


def voice_of(story, role):
    """(speaker, borrowed) for the quoted words in a scene."""
    sc = scene(story, role)
    v = sc.get("voice") or ("monster" if sc["shot"] in MONSTER_SHOTS else "parent")
    return ("creature", False) if v == "monster" else ("kid", False) if v == "kid" else (story["who"], v in ("copy", "learning"))


# The voice under the effects, for each monster. "design" is for voices built from words, "kokoro" is the basic voice.
BODIES = {
    "stranger": dict(design="A soft-spoken, overly polite middle-aged man, quiet and unhurried, smiling while he talks, speaking very close.", kokoro=dict(voice="bm_lewis", speed=0.84)),
    "hollow": dict(design="A dry, tired old man's whispery voice with almost no tone in it, very slow, emotionless.", kokoro=dict(voice="bm_george", speed=0.78)),
    "rougarou": dict(design="A huge man with a very deep, rough, hungry voice, slow, growling low in his chest.", kokoro=dict(voice="am_fenrir", speed=0.82)),
    "llorona": dict(design="A grieving young woman, voice trembling and close to tears, slow, pleading, almost singing.", kokoro=dict(voice="af_nicole", speed=0.86)),
    "scarecrow": dict(design="A thin, raspy, cracked old man's voice, dry as straw, slow and flat.", kokoro=dict(voice="am_adam", speed=0.82)),
}


def monster_speaker(who, story, role):
    """Turn a speaker into this story's monster: its own voice plus its own effects (monster_voice.py)."""
    kind = story["creature"]
    who = {k: v for k, v in who.items() if k not in ("pitch", "echo", "whisper")}
    if who["id"].endswith("_mimic"):
        who["monster"] = "learning" if is_tale(story) and scene(story, role).get("voice") == "learning" else "copy"
        who["voice"] = who["id"].split("_")[0]
    elif kind == "double":
        # What it sounds like when it stops pretending: the parent's own voice, taken apart.
        from .shorts import SPEAKERS

        base = SPEAKERS[story["who"]]
        who.update(design=base["design"], kokoro=dict(base["kokoro"], speed=0.8), voice=story["who"], monster="double")
    else:
        who.update(BODIES.get(kind, BODIES["stranger"]), voice="monster " + kind, monster=kind)
    last = order(story)[-1] if is_tale(story) else "last"
    return dict(who, hard=True) if role == last else who


def monster_kind(story):
    """What the drawing code needs: strangers and copies are designed from the title."""
    kind = story["creature"]
    if kind == "stranger":
        return "stranger|" + story["title"]
    if kind == "double":
        return f"double|{story['who']}~{story['title']}"
    return kind


# ---------------------------------------------------------------- quality checks

def _plain(text):
    return re.sub(r"[^a-z0-9 ]", "", text.lower())


def check(tale, used_titles=(), recent=()):
    """Reasons a tale can't be used; empty when it's good. recent: earlier tales, newest first."""
    bad = []
    scenes = tale.get("scenes") or []
    low, high = (9, 18) if tale.get("format") == OPEN else (11, 17)
    if not low <= len(scenes) <= high:
        return [f"needs {low} to {high} scenes, has {len(scenes)}"]
    free = tale.get("format") == OPEN
    if tale.get("format") not in FORMATS and not free:
        bad.append("unknown format")
    if tale.get("creature") not in MONSTERS:
        bad.append("unknown monster")
    if tale.get("who") not in PARENTS:
        bad.append("unknown parent")
    title = (tale.get("title") or "").strip()
    if not 1 <= len(title.split()) <= 7 or title.casefold() in {t.casefold() for t in used_titles}:
        bad.append("title is missing, too long or already used")
    shots = [s.get("shot") for s in scenes]
    unknown = sorted({str(s) for s in shots if s not in SHOTS})
    if unknown:
        return bad + ["unknown shots: " + ", ".join(unknown)]
    for n, (sc, shot) in enumerate(zip(scenes, shots), 1):
        line, text = str(sc.get("line") or ""), str(sc.get("text") or "")
        words = len(line.split())
        if not 1 <= words <= 19 or "[[" in line:
            bad.append(f"scene {n}: a line must be 1 to 19 words")
        if len(re.findall(r"[“”\"]", line)) % 2:
            bad.append(f"scene {n}: unclosed quote")
        if re.search(r"[“\"]", line) and (sc.get("voice") or "") not in VOICES:
            bad.append(f"scene {n}: say who speaks the quoted words (voice)")
        if shot in NEEDS_TEXT and not text.strip():
            bad.append(f"scene {n}: {shot} needs text")
        if len(text.split()) > 12 or len(text) > 60:
            bad.append(f"scene {n}: text on screen is too long")
        if shot == "clock" and not re.fullmatch(r"(1[0-2]|[1-9]):[0-5]\d", text.strip()):
            bad.append(f"scene {n}: clock text must be a time like 3:07")
        if n > 1 and shot == shots[n - 2]:
            bad.append(f"scenes {n - 1} and {n} use the same shot")
    # Keep the pictures as lively as the approved test: many places, and the monster on screen often.
    if len(set(shots)) < 8:
        bad.append("use at least 8 different shots")
    if max(shots.count(s) for s in set(shots)) > 5:
        bad.append("one shot is used too often")
    if sum(s in MONSTER_SHOTS for s in shots) < (1 if tale.get("format") in ("imposter", OPEN) else 2):
        bad.append("show the monster in at least 2 shots")
    if shots[-1] not in MONSTER_SHOTS and not free:
        bad.append("the last shot must show the monster or the reveal")
    if len(scenes[-1].get("line", "").split()) > (12 if free else 9):
        bad.append("the last line must be shorter")
    if free:
        shape = str(tale.get("shape") or "")
        if len(shape.split()) < 5:
            bad.append("describe the structure you invented in 'shape', in one sentence")
        for old in recent:
            if old.get("shape") and SequenceMatcher(None, _plain(shape), _plain(old["shape"]), autojunk=False).ratio() > 0.7:
                bad.append(f"the structure is too close to '{old['title']}'")
    if re.search(r"\bhas (one|1) rule\b", scenes[0].get("line", ""), re.I):
        bad.append("don't open with 'has one rule'")
    text = _plain(" ".join(s.get("line", "") for s in scenes))
    for old in recent:
        old_shots = [s["shot"] for s in old["scenes"]]
        if SequenceMatcher(None, shots, old_shots, autojunk=False).ratio() > 0.6:
            bad.append(f"the order of shots is too close to '{old['title']}'")
        old_text = _plain(" ".join(s["line"] for s in old["scenes"]))
        shared = {tuple(w) for w in zip(text.split(), text.split()[1:], text.split()[2:], text.split()[3:])} & {
            tuple(w) for w in zip(old_text.split(), old_text.split()[1:], old_text.split()[2:], old_text.split()[3:])}
        if len(shared) > 12:
            bad.append(f"the wording is too close to '{old['title']}'")
    return bad


def past(folder):
    """Tales already made, newest first."""
    out = []
    for path in sorted(folder.parent.glob("*/storyboard.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            story = json.loads(path.read_text()).get("story") or {}
        except (OSError, ValueError):
            continue
        if is_tale(story) and path.with_name("story.mp4").exists():
            out.append(story)
    return out


def next_format(made):
    """Every other video invents its own structure; the ones between use a format that hasn't been used lately."""
    if not made or made[0].get("format") != OPEN:
        return OPEN
    recent = [t.get("format") for t in made if t.get("format") in FORMATS]
    unused = [f for f in FORMATS if f not in recent]
    if unused:
        return secrets.choice(unused)
    oldest = sorted(FORMATS, key=lambda f: -recent.index(f))
    return secrets.choice(oldest[:4])


# ---------------------------------------------------------------- writing

def _claude():
    """Claude Code on this computer, if installed. HORROR_WRITER=local turns it off."""
    if os.environ.get("HORROR_WRITER") == "local":
        return None
    for path in (shutil.which("claude"), Path.home() / ".local/bin/claude"):
        if path and Path(path).exists():
            return str(path)
    return None


def _ask_claude(prompt):
    """Ask Claude Code for text only: no tools, run in an empty folder."""
    with tempfile.TemporaryDirectory() as empty:
        got = subprocess.run([_claude(), "-p", "--output-format", "json", "--tools", ""], input=prompt, cwd=empty,
                             capture_output=True, text=True, timeout=300)
    if got.returncode:
        raise RuntimeError((got.stderr or got.stdout).strip()[-300:])
    text = json.loads(got.stdout)["result"]
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def brief(fmt, made, used_titles, problems=()):
    """The writer's instructions."""
    example = next(t for t in TALES if t["format"] != fmt and t["title"] in {x["title"] for x in secrets.SystemRandom().sample(TALES, 5)})
    spark = {k: secrets.choice(v) for k, v in SPARKS.items()}
    return "\n\n".join([
        "Write one original animated horror short for TikTok, about 60 to 75 seconds. Reply with one JSON object only.",
        "FORMAT for this one: " + OPEN_BRIEF + " Two directions to react to, not to copy: " + "; ".join(secrets.SystemRandom().sample(MOVES, 2)) + "."
        if fmt == OPEN else f"FORMAT for this one: {fmt}. {FORMATS[fmt]}",
        "STRUCTURES ALREADY USED, don't repeat them:\n" + "\n".join(f"- {t['shape']}" for t in (made or [])[:30] + TALES if t.get("shape")) if fmt == OPEN else "",
        "Loose ideas to start from (use, bend or drop them): " + json.dumps(spark),
        "WRITING\n- " + ("Anyone or anything can tell it, but the pictures always show a child's home at night, through the child's eyes. " if fmt == OPEN else "Told by a kid, as 'I' or 'you'. ") + "Plain spoken words. No gore, no one is hurt on screen.\n"
        "- Make it truly scary. Quiet and specific beats loud: one normal thing at home that is slightly wrong, noticed too late. "
        "The kid is calm; the details are not. The scariest line should be a soft one. Jokes only in the visitor format.\n"
        "- The first line hooks in under 12 words: a strange fact, not a warning. Never '... has one rule'.\n"
        "- One clear idea. Plant something early that the ending turns around. The ending must surprise AND make sense.\n"
        + ("- 10 to 16 scenes. " if fmt == OPEN else "- 12 to 15 scenes. ") + "Most lines are 5 to 14 words. Mix narration with quoted dialogue.\n"
        + ("- End however your structure needs to, on a short line that makes people want to comment.\n" if fmt == OPEN else "- The last line is spoken by the monster, short, and makes people want to comment.\n") +
        "- Don't follow the example's plot, order or phrases. It shows the level, not the shape.",
        "PICTURES\nEach scene uses one shot. The line must fit what the shot shows. Never use the same shot twice in a row, "
        "use at least 8 different ones, " + ("and show the monster at least once." if fmt == OPEN else "show the monster at least 3 times, and end on a monster shot.") + "\n"
        + "\n".join(f"- {k}: {v[0]}" for k, v in SHOTS.items()),
        "MONSTERS\n" + "\n".join(f"- {k}: {v}" for k, v in MONSTERS.items()) + "\nPrefer stranger unless another one truly fits the idea.",
        'JSON SHAPE\n{"title": "2 to 6 words", "format": "%s", "shape": "only for an invented structure: one sentence describing it", "who": "mom|dad|grandpa|grandma", "creature": "a monster key", "time": "3:07", '
        '"card_a": "choice 1, under 4 words", "card_b": "choice 2, under 4 words", "scenes": [{"shot": "...", "line": "...", "text": "words on screen, or empty", '
        '"voice": "who says the quoted words: parent, monster, kid, copy (monster using the parent\'s voice perfectly), learning (monster getting that voice wrong), buried (the real parent, trapped behind a wall or floor), or empty"}]}\n'
        "Put spoken words in curly quotes “like this”.",
        "EXAMPLE OF THE LEVEL (a different format)\n" + json.dumps(example, ensure_ascii=False),
        "ALREADY USED, stay far away from these titles and ideas:\n" + "\n".join(
            [f"- {t['title']}: {t['scenes'][0]['line']}" for t in (made or [])[:20] + TALES] + [f"- {t}" for t in list(used_titles)[-30:]]),
        "Your last draft had these problems, fix them all: " + "; ".join(problems) if problems else "",
    ]).strip()


def _tidy(got, fmt):
    tale = {k: got.get(k) or "" for k in ("title", "shape", "who", "creature", "time", "card_a", "card_b")}
    tale["format"] = fmt
    tale["scenes"] = [dict(shot=str(s.get("shot") or ""), line=re.sub(r'"([^"]*)"', r"“\1”", str(s.get("line") or "")).strip(),
                           text=str(s.get("text") or "").strip(), voice=str(s.get("voice") or "").strip())
                      for s in got.get("scenes") or [] if isinstance(s, dict)]
    for s in tale["scenes"]:
        if s["voice"] not in VOICES:
            s["voice"] = ""
    if not re.fullmatch(r"(1[0-2]|[1-9]):[0-5]\d", tale["time"]):
        tale["time"] = "3:07"
    return tale


def write(log, made, used_titles):
    """A new tale from Claude Code, or None when it isn't available or keeps failing the checks."""
    if not _claude():
        return None
    fmt = next_format(made)
    problems = []
    for attempt in range(3):
        log("Writing a new story · " + ("inventing its own structure" if fmt == OPEN else fmt) if not attempt else "Rewriting the story after quality checks")
        try:
            tale = _tidy(_ask_claude(brief(fmt, made, used_titles, problems)), fmt)
        except (RuntimeError, ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
            log(f"Claude Code couldn't write this one: {str(exc)[:160]}")
            return None
        problems = check(tale, used_titles, made[:8] + TALES)
        if not problems:
            return finish(tale)
        log("Story failed checks: " + "; ".join(problems[:3]))
    return None


def retell(log, made, used_titles):
    """Local fallback: the small local model writes a new story over an existing tale's pictures."""
    from .storyboard import SceneError, ask, schema

    recent = [t.get("format") for t in made[:4]]
    options = [t for t in TALES if t["format"] not in recent] or TALES
    string = dict(type="string")
    for attempt in range(4):
        base = secrets.choice(options)
        log("Writing a new story with the local writer" if not attempt else "Trying a different story")
        spark = {k: secrets.choice(v) for k, v in SPARKS.items()}
        fields = {f"line_{n + 1}": string for n in range(len(base["scenes"]))}
        try:
            got = ask("Write a new short horror story for a kid narrator. Give one spoken line, 4 to 14 words, for each picture, in order. "
                      "Each line must fit its picture. Do not reuse the old story's idea or words. Keep quoted speech where the old line has it. "
                      + FORMATS.get(base["format"], ""),
                      dict(ideas=spark, pictures={f"line_{n + 1}": dict(shows=SHOTS[s["shot"]][0], words_on_screen=s["text"], old_line=s["line"]) for n, s in enumerate(base["scenes"])}),
                      schema(dict(title=string, **fields)), release=attempt == 3)
        except SceneError:
            return None
        tale = json.loads(json.dumps(base))
        tale["title"] = got["title"].strip()
        for n, s in enumerate(tale["scenes"]):
            s["line"] = re.sub(r'"([^"]*)"', r"“\1”", got[f"line_{n + 1}"]).strip()
            if s["voice"] and "“" not in s["line"]:
                s["line"] = "“" + s["line"] + "”"
        problems = [p for p in check(tale, used_titles) if "voice" not in p]
        same = sum(SequenceMatcher(None, _plain(a["line"]), _plain(b["line"])).ratio() > 0.7 for a, b in zip(tale["scenes"], base["scenes"]))
        if not problems and same <= 3:
            return finish(tale)
        log("Story failed checks: " + "; ".join(problems[:3] or ["too close to the old one"]))
    return None


def pick(folder, log, history):
    """The next story to make. Order: a newly written one, a finished sample not used yet, a local rewrite."""
    made = past(folder)
    used = set(history)
    tale = write(log, made, used)
    if tale:
        return tale
    fresh = [t for t in TALES if t["title"].casefold() not in used]
    if fresh:
        recent = [t.get("format") for t in made[:4]]
        return finish(next((t for t in fresh if t["format"] not in recent), fresh[0]))
    return retell(log, made, used)


if __name__ == "__main__":
    # python -m videotypes.reddit_story.tales story.json   → check a tale, and with --make render it
    import argparse
    import uuid

    ap = argparse.ArgumentParser(description="Check a horror tale, and make its video.")
    ap.add_argument("tale", help="path to a tale .json, or the title of a built-in one")
    ap.add_argument("--make", action="store_true", help="render the video")
    args = ap.parse_args()
    built_in = next((t for t in TALES if t["title"].casefold() == args.tale.casefold()), None)
    data = built_in or json.loads(Path(args.tale).read_text())
    issues = check(data)
    print("\n".join("- " + p for p in issues) or "This tale passes every check.")
    if args.make and not issues:
        from .shorts import make_tale
        from .studio import output

        dest = output / uuid.uuid4().hex
        dest.mkdir(parents=True)
        make_tale(finish(data), dest, print)
        print(dest / "story.mp4")
    raise SystemExit(1 if issues else 0)
