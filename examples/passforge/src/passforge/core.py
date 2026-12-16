"""PassForge core: secure password/passphrase generation + strength estimation.

Uses the `secrets` module (CSPRNG). Nothing is stored or transmitted.
"""
import math, secrets, string

CLASSES = {
    "lower": string.ascii_lowercase,
    "upper": string.ascii_uppercase,
    "digits": string.digits,
    "symbols": "!@#$%^&*()-_=+[]{}<>?",
}
AMBIGUOUS = set("l1IO0")

WORDS = """apple river mountain cedar harbor lantern meadow falcon willow ember
cobalt velvet marble otter juniper saffron tundra beacon cinder driftwood
glacier harvest inkwell jasmine kettle lagoon magnet nectar obsidian prairie
quartz raven saddle timber umbra violet walnut xenon yellow zephyr anchor
breeze canyon delta eclipse fjord granite horizon island jungle karma
lemon meteor nomad ocean pepper quiver rocket solar tapestry urban voyage
whisper yellowstone zeal atlas birch compass dune elm forest garnet hazel
iris jade koala lotus mesa nutmeg onyx pine quill ridge summit tide""".split()

def generate_password(length=20, classes=("lower", "upper", "digits", "symbols"),
                      avoid_ambiguous=True, rng=None):
    if length < 8: raise ValueError("Password length must be at least 8")
    pools = []
    for name in classes:
        if name not in CLASSES: raise ValueError(f"Unknown character class: {name}")
        pool = CLASSES[name]
        if avoid_ambiguous:
            pool = "".join(c for c in pool if c not in AMBIGUOUS)
        pools.append(pool)
    if not pools: raise ValueError("Select at least one character class")
    choose = (rng.choice if rng else secrets.choice)
    # Guarantee at least one character from every selected class.
    chars = [choose(pool) for pool in pools]
    alphabet = "".join(pools)
    chars += [choose(alphabet) for _ in range(length - len(chars))]
    # Fisher-Yates shuffle with the same source of randomness.
    randbelow = (rng.randrange if rng else secrets.randbelow)
    for i in range(len(chars) - 1, 0, -1):
        j = randbelow(i + 1) if rng else secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]
    return "".join(chars[:length])

def generate_passphrase(words=5, separator="-", capitalize=True, add_digit=True, rng=None):
    if words < 3: raise ValueError("Passphrase needs at least 3 words")
    choose = (rng.choice if rng else secrets.choice)
    picked = [choose(WORDS) for _ in range(words)]
    if capitalize: picked = [w.capitalize() for w in picked]
    phrase = separator.join(picked)
    if add_digit:
        phrase += separator + str((rng.randrange(100) if rng else secrets.randbelow(100)))
    return phrase

def entropy_bits(secret):
    """Rough entropy estimate from length and character-class pool size."""
    pool = 0
    if any(c.islower() for c in secret): pool += 26
    if any(c.isupper() for c in secret): pool += 26
    if any(c.isdigit() for c in secret): pool += 10
    if any(c in CLASSES["symbols"] for c in secret): pool += len(CLASSES["symbols"])
    if pool == 0: return 0.0
    return round(len(secret) * math.log2(pool), 1)

def strength(secret):
    bits = entropy_bits(secret)
    label = ("weak" if bits < 40 else "fair" if bits < 60 else
             "strong" if bits < 90 else "excellent")
    return {"entropy_bits": bits, "label": label, "length": len(secret)}
