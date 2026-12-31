"""The player's fixed settings. Nothing outside this file may change them."""

CHUNK_WORDS = 100  # about how much of an article body goes into one note
NOTES_PER_CLUE = 6  # how many notes the player looks at for one clue

MAX_CANDIDATES = 3
MIN_CONFIDENCE = 25.0  # out of 100; below this the player has no idea
MAX_TRIES = 2  # per word

MAX_TOKENS = 200
TEMPERATURE = 0.0
SEED = 0
