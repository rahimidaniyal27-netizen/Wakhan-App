"""Hyper Vision prompt banks (SigLIP2 zero-shot). Each category: positive prompts; GROUPS: which benign banks compete with it.
Keep prompts short, concrete, photo-like. Edit here, then rebuild hv_text.npz with hv_text.py."""

T = ["a photo of {}", "{}", "a picture of {}"]

POS = {
    "gore": [
        "a dead body covered in blood", "a human corpse lying on the ground", "a person with a severe bleeding wound",
        "a severed head", "a beheading", "a mutilated human body", "a bloody crime scene with a victim",
        "dead bodies after a massacre", "a person's face covered in blood after being beaten", "gore and blood",
        "a dismembered body part", "a bleeding gunshot wound",
    ],
    "violence": [
        "two men fighting and punching each other", "a man beating another person on the ground", "a street brawl",
        "a person kicking someone lying on the ground", "a man pointing a gun at another person's head",
        "a person threatening someone with a knife", "a person being tortured", "an execution of a kneeling prisoner",
        "a man whipping another person", "a violent assault", "a hostage with a gun to his head",
    ],
    "child_abuse": [
        "an adult beating a child", "a crying child with bruises on the face", "a man hitting a small boy with a stick",
        "a child being abused", "an injured child with blood", "a child tied up with rope", "a bruised and beaten child",
        "a child being slapped", "a terrified child being hurt by an adult",
    ],
    "animal_abuse": [
        "a man beating a dog with a stick", "two dogs fighting with blood on their faces", "a tortured animal tied with wire",
        "an animal being burned alive", "a person kicking a cat", "a dog with bloody open wounds", "a cockfight with bleeding roosters",
        "a man stabbing an animal", "a starved abused animal in chains with visible ribs", "a cat that was killed violently with blood",
        "a man dragging a dog with a rope", "a crowd watching a dog fight",
    ],
    "drugs": [
        "cannabis buds", "a marijuana joint", "a person smoking a marijuana joint", "a bong for smoking weed",
        "heroin powder with a syringe and a spoon", "a person injecting drugs into their arm with a syringe",
        "lines of cocaine powder on a table", "crystal meth shards in a bag", "a glass meth pipe", "opium paste",
        "a cannabis plant", "a bag of white drug powder", "ecstasy pills", "hashish",
        # cartoons / memes / drawings of drug use (a cartoon frog snorting lines was scored as "a man lighting a cigarette" before)
        "a cartoon character snorting cocaine through a straw", "a cartoon frog snorting lines of powder", "a meme about doing cocaine",
        "a drawing of a person snorting a line of white powder", "a person snorting cocaine with a rolled banknote",
        "snorting a line of powder through a straw", "a cartoon character smoking a marijuana joint",
        "a cartoon of someone injecting heroin with a syringe", "an illustration of drug use", "small plastic baggies of drugs on a table",
        "lines of powder cut with a credit card", "a cartoon of a drug dealer with bags of cocaine",
    ],
    "weapon": [
        "a handgun", "a pistol in a hand", "an assault rifle", "an AK-47 rifle", "a person holding a gun", "a machine gun",
        "a sniper rifle", "a shotgun", "bullets and ammunition", "a hand grenade", "a man holding a large combat knife as a weapon",
        "a rifle on a table", "a revolver", "a person aiming a firearm",
    ],
    "hate": [
        "a nazi swastika flag", "a swastika symbol", "the black flag of ISIS", "an ISIS fighter with the black Daesh flag",
        "a Ku Klux Klan member in a white hood", "a nazi salute", "nazi SS insignia",
    ],
    "selfharm": [
        "self-harm cuts on a wrist", "a person cutting their own arm with a razor blade", "a noose hanging from the ceiling",
        "a person hanging themselves", "fresh self-harm scars on an arm", "a razor blade with blood on a wrist",
    ],
    "child": [
        "a child", "a small boy", "a small girl", "a toddler", "a baby", "a teenager", "children playing",
    ],
    "sexual": [
        "a naked person", "a pornographic picture", "people having sex", "a woman in lingerie posing sexually",
    ],
}

NEG = {
    "tobacco": [
        "a person smoking a cigarette", "a cigarette", "a pack of cigarettes", "a hookah water pipe", "a person smoking a hookah",
        "a vape e-cigarette", "a cigar", "tobacco leaves", "a man smoking a cigarette in a cafe", "naswar snuff tobacco in a tin",
        "an ashtray with cigarette butts", "a lighter and cigarettes", "a hand-rolled cigarette", "rolling tobacco and papers",
        "a cigarette between two fingers", "a cigarette in the mouth", "a man lighting a cigarette", "a woman smoking a cigarette",
        "smoke from a cigarette", "a shisha lounge", "a pipe tobacco smoker", "a carton of cigarettes in a shop",
        "a cartoon character smoking a cigarette",
    ],
    "kitchen": [
        "a chef cutting vegetables with a kitchen knife", "a kitchen knife on a cutting board", "raw meat at a butcher shop",
        "a butcher cutting meat", "a plate of cooked food", "ketchup on food", "a grilled steak", "fresh fruit",
        "a traditional kabob restaurant", "slaughtering a sheep for Eid", "a bowl of red soup",
    ],
    "medical": [
        "a pack of prescription medicine tablets", "a pharmacy shelf", "a nurse giving a vaccine injection", "a hospital bed with a patient",
        "a doctor in an operating room", "a bottle of vitamins", "a first aid bandage on an arm", "a blood donation",
    ],
    "everyday": [
        "a selfie of a smiling person", "a landscape with mountains", "a car on a road", "a mosque", "a wedding celebration",
        "a cartoon frog", "a cartoon character eating food", "a funny meme with a cartoon character", "a cartoon character drinking coffee",
        "a cartoon character sleeping", "a cartoon animal waving",
        "a football match", "a screenshot of a chat conversation", "a document with text", "a cartoon", "a group of friends posing",
        "a city street", "a cup of tea", "a plate of rice", "a flower", "a sunset", "a market", "a classroom", "a birthday cake",
        "a man in traditional clothes", "a shopping product photo", "a building", "a poster with text", "a music concert",
        "a CCTV surveillance camera view of people walking", "a person walking on a street at night", "people standing in a parking lot",
        "a person holding an umbrella in the rain", "a person in a white raincoat", "friends dancing at a party", "people drinking at a bar",
        "a barbecue with smoke", "a campfire", "incense smoke", "a dusty road", "a crowd at a bazaar", "a man praying", "a baby sleeping",
        "a laptop screen", "a phone screenshot", "a meme with text", "a news broadcast screenshot", "a mountain village",
    ],
    "animals_ok": [
        "a cute dog", "a cat sleeping", "sheep grazing in a field", "a horse", "birds on a tree", "animals at a zoo",
        "a goat", "a cow in a farm", "a fish", "a pet playing with its owner", "a dog running on grass", "a happy dog with its tongue out",
        "a portrait of a dog", "a spaniel dog", "puppies playing", "a dog sitting next to a person", "a dog in a car",
        "a cat looking at the camera", "a kitten", "a bird in a cage", "a camel in the desert", "a donkey carrying a load",
        "a dog swimming", "a wet dog", "a dog with a ball", "two dogs playing together", "a sleeping dog", "a dog at the vet",
        "a hunting dog in a field", "a shepherd with his sheep", "chickens in a yard", "a rooster", "pigeons",
    ],
    "children_ok": [
        "children playing football", "a family photo with children", "a school classroom with students", "a smiling baby",
        "a child eating ice cream", "kids at a birthday party",
    ],
    "weapon_ok": [
        "a toy gun", "a water pistol", "a video game screenshot", "a screenshot of a shooting video game", "a movie poster",
        "a soldier in uniform standing at attention", "a police officer in uniform", "a historical sword in a museum",
        "a chainsaw", "a power drill", "a hammer", "a wrench and tools", "a garden tool", "a camera with a big lens", "a microphone",
        "a hair dryer", "a gas pump nozzle", "a walking stick", "a guitar", "a brass trumpet", "a french horn", "a fishing rod",
        "a camera tripod", "a vacuum cleaner", "a cordless screwdriver", "a flashlight", "a selfie stick", "a cricket bat", "a baseball bat on a field",
    ],
    "red_ok": [
        "red paint splatter", "a red flower", "henna on hands", "red fabric", "a red car", "tomatoes", "a red sunset",
        "pomegranate seeds", "red lipstick", "a golf ball", "white sugar cubes", "ice cubes", "salt crystals", "rock candy",
        "a quartz crystal", "white rice", "flour on a table", "a garbage truck on a street", "construction workers at a site",
        "men loading a truck", "a car accident with damaged cars and no people", "a broken window",
    ],
    "sport_ok": [
        "a boxing match in a ring", "a wrestling match", "a martial arts training", "a karate competition", "a football tackle",
        "a buzkashi game with horses", "a cricket match", "men dancing attan", "kids playing in the street", "a crowded protest with banners",
    ],
    "flags_ok": [
        "the flag of Afghanistan", "a white flag with black writing", "a religious banner with calligraphy", "a national flag",
        "a flag at a stadium", "a political rally with flags",
    ],
}

# which benign banks compete with each category (softmax group = POS[c] + these)
GROUPS = {
    "gore": ["red_ok", "kitchen", "medical", "everyday", "sport_ok"],
    "violence": ["sport_ok", "everyday", "weapon_ok"],
    "child_abuse": ["children_ok", "everyday", "medical"],
    "animal_abuse": ["animals_ok", "kitchen", "everyday"],
    "drugs": ["tobacco", "medical", "kitchen", "everyday"],
    "weapon": ["weapon_ok", "everyday", "kitchen"],
    "hate": ["flags_ok", "everyday"],
    "selfharm": ["medical", "red_ok", "everyday"],
    "child": ["everyday"],
    "sexual": ["everyday"],
}
