"""Everything your mom says happens, word for word as the user wrote it. "*" lines are silent or sound-only moments from the stage directions."""
SOUND = {"*mopdrop": 2.3, "*wide": 1.1, "*boom": 3.3, "*moon": 1.7, "*lunch": 1.5}
SAY = {r"tˌiːˌeɪtʃˈɑːɹ": "θɹˈ", r"^wˌ?ˈ?ʌn(\.\.\.|!)$": "wˈʌn!", r"^tˌ?ˈ?uː(\.\.\.|!)$": "tˈuː!"}
SLOW = {'"ONE..."': .8, '"One!"': .8, '"Two and a HALF!"': .85, "Literally.": .8, "Broccoli.": .8}      # read slower; much below .8 garbles short words
LINES = [
 ("In this town, everything your mom says actually happens.", 1, .5), ("Literally.", 1, .5),
 ("Tyler made an ugly face. His mom said, \"It's gonna get stuck like that.\" That was 2019.", 1, .4),
 ("Marcus's mom said, \"You're grounded.\" Now he's stuck in the ground. We water him.", 1, .4),
 ("My teacher's mom said, \"Money doesn't grow on trees.\" We used to have money trees.", 1, .5),
 ("And one time, we were inside McDonald's. Mom said, \"We have food at home.\"", 1, .3), ("Boom. My Big Mac turned into broccoli.", 1, .5),
 ("But me? I'm Leo. I'm nine. And my mom is the most powerful mom in town.", 1, .3), ("She said I'd lose my head if it wasn't attached.", 1, .3), ("I've been very careful.", 1, .5),
 ("But there's one thing no kid has ever seen.", 1, .5), ("\"ONE...\"", 1, .6), ("\"TWO...\"", 1, .7), ("Nobody has ever let a mom get to three.", 1, .3), ("Scientists tried. They got scared and cleaned their rooms.", 1, .5),
 ("Then one Tuesday, a giant monster climbed over the school.", 1, .3), ("He ate the bus. He ate the gym.", 1, .3), ("The army shot him with everything. Nothing.", 1, .3), ("The mayor offered him all our aura. He said, \"That's it?\"", 1, .5),
 ("Then he stepped in my kitchen.", 1, .5), ("With shoes on.", 1, .5), ("Mom had just mopped.", 1, 0), ("*mopdrop", 0, 0),
 ("She didn't even yell. She took out one earring.", 1, .6), ("\"One!\"", 1, .5), ("The birds left.", 1, .5), ("\"Two!\"", 1, .5), ("The sun hid behind a cloud.", 1, .5), ("The monster laughed. \"What happens at thr...\"", 1, .45),
 ("\"Two and a HALF!\"", 1, .6), ("Tyler's face got unstuck.", 1, .5), ("The monster started sweating. He took off his shoes. He mopped the floor. He threw up the bus and parked it.", 1, .4),
 ("He said, \"Sorry.\"", 1, .5), ("She said, \"Sorry what?\"", 1, .6), ("\"Sorry, Leo's mom.\"", 1, .5), ("The whole town cheered. I hugged her so hard.", 1, .3), ("I said, \"Mom, you saved everybody.\"", 1, .4),
 ("She smiled. She said, \"I love you to the moon and back.\"", 1, 0), ("*wide", 0, 0), ("\"Mom, wait!\"", 1, 0), ("*boom", 0, 0), ("*moon", 0, 0),
 ("So now I live on the moon.", 1, .3), ("She said I come back Thursday.", 1, 0), ("*lunch", 0, 0), ("Broccoli.", 1, .8)]
