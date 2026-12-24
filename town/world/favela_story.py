"""I from favela, word for word as the user wrote it. "*" lines are the real clips from the user's videos, not read by the narrator."""
SOUND = {"*line": 3.95, "*favela": 1.12, "*disrespect": 1.2, "*disrespectshotta": 2.62, "*huss": 2.76, "*dance": 6.6, "*roll": 2.6, "*monsterdance": 3.2, "*mayordance": 2.6, "*teacherdance": 2.6, "*chomp1": .75, "*chomp2": .75}
OPEN = [("In this town, everybody says,", 1, 0), ("*line", 0, 0), ("Nobody here is from favela.", 1, .3), ("This is Nebraska.", 1, .5)]
HUSS = [("So while they were out partying, I was in the driveway.", 1, .3), ("*huss", 0, 0), ("*dance", 0, 0)]
LINES = OPEN + [
 ("But that's the rule. You get disrespected, you say the line, you shoot a three.", 1, .25), ("Miss, and you lose all your aura.", 1, .5),
 ("My teacher got called mid.", 1, 0), ("*favela", 0, 0), ("Airball. Minus nine thousand aura.", 1, .3),
 ("The dentist said I had six cavities. I said, \"Or seven?\" The whole office got evacuated.", 1, .4),
 ("A baby came out yelling, \"Hi, I was just born.\"", 1, 0), ("*favela", 0, 0), ("Nothing but net.", 1, .3), ("The mayor's cortisol is so high, it has its own zip code.", 1, .5),
 ("But me? I'm João. I'm ten. I just moved here.", 1, .25), ("I say \"please\" and \"thank you.\" Everyone says I have zero aura.", 1, .3)] + HUSS + [
 ("Then one Tuesday, the sky turned red.", 1, .3), ("A giant monster stepped over the Walmart.", 1, .3), ("He said, \"Dance, or I eat the town.\"", 1, .1), ("*monsterdance", 0, 0),
 ("The mayor hit the griddy.", 1, 0), ("*mayordance", 0, 0), ("Eaten.", 1, 0), ("*chomp1", 0, 0), ("My teacher did the robot.", 1, 0), ("*teacherdance", 0, 0), ("Eaten.", 1, 0), ("*chomp2", 0, 0), ("The baby said, \"I should've stayed in there.\"", 1, .5),
 ("Then the monster pointed at me. \"You. Tiny. You're chopped.\"", 1, .3), ("*roll", 0, 0), ("I picked it up. I said, \"Sir.\"", 1, 0), ("*favela", 0, 0),
 ("The monster laughed. \"Everybody says that.\"", 1, .3), ("I said, \"No. Like... actually. My grandma's still there. She says hi.\"", 1, .5),
 ("The monster stopped laughing.", 1, .3), ("\"...For real for real?\"", 1, .5), ("*disrespectshotta", 0, 0),
 ("From the driveway. Over the Walmart. Off the moon.", 1, .3), ("Swish. Right down his throat.", 1, .3), ("He coughed up the mayor, my teacher, and GTA 6.", 1, .5),
 ("The whole town went silent. The mayor took off his sunglasses.", 1, .3), ("\"João... we have to be honest. We're from Nebraska.\"", 1, .3), ("I said, \"I know. There's corn everywhere.\"", 1, .5),
 ("So now there's a new rule.", 1, .3), ("\"I from Nebraska.", 1, 0), ("*disrespect", 0, 0), ("I corn you.\"", 1, .8)]
