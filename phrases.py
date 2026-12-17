"""Small local grammar. Only whole, unambiguous requests match."""
import re

LEADS = ("can", "could", "would", "will", "please", "uh", "uhh", "um", "umm", "like",
         "do", "just", "okay", "ok", "go", "let's", "hey", "i", "you", "so",
         "take", "make", "grab", "capture", "snap", "save", "screenshot", "screen",
         "record", "start", "begin", "stop", "end", "finish")
PREFIX = re.compile(r"^(?:hey frame|(?:can|could|would|will) you|do (?:that|the) thing|"
                    r"i (?:want|need) you to|i(?:'d| would) like (?:you to )?|go ahead and|"
                    r"let's|please|just|okay|ok|so|like|you know)\b *")
PHOTO = re.compile(r"(?:(?:take|make|grab|capture|snap|save) (?:me )?)?(?:(?:a|the|one|another|quick) )*"
                   r"(?:screen ?shot|screen capture|snapshot|picture of (?:the|my) screen)")
MOVIE = re.compile(r"(start|begin|stop|end|finish) (?:(?:a|the|my|this|our|new|screen|video) )*"
                   r"recording(?: (?:the |my )?screen)?")

def parse(text):
    words = re.sub(r"[^a-z0-9' ]+", " ", text.lower().replace("’", "'"))
    words = " ".join(w for w in words.split() if not re.fullmatch(r"u+h+|u+m+|erm+|ah+", w))
    while True:
        rest = PREFIX.sub("", words, count=1)
        if rest == words:
            break
        words = rest
    words = re.sub(r"(?: (?:please|for me|right now|now|thanks|thank you))+$", "", words)
    if PHOTO.fullmatch(words) or words in ("capture the screen", "capture my screen"):
        return "screenshot", words
    mic = re.fullmatch(r"(?:start recording|record my screen) (with|without) (?:the |my |a )?(?:mic|microphone)", words)
    if mic:
        return ("mic" if mic[1] == "with" else "silent"), words
    if words in ("record", "record my screen", "record the screen", "start recording video"):
        return "start", words
    m = MOVIE.fullmatch(words)
    if m:
        return ("start" if m[1] in ("start", "begin") else "stop"), words
    return None, words
