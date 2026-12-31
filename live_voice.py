"""Optional incremental Parakeet decoding for the pinned Frametop Voice release."""
import asyncio
import hashlib
from pathlib import Path
import runpy
import sys

PIN = "41b14cbef62ec576a928f0a9358fd953259fbcec411a27be20ee87f03cc9ea3d"


class LiveWords:
    """Append only the prefix shared by successive decodes. Never edit a terminal."""
    def __init__(self, voice, chunks, take, join, allowed):
        self.voice, self.chunks, self.take = voice, chunks, take
        self.join, self.allowed = join, allowed
        self.job = None
        self.next_check = 9
        self.start = 0
        self.previous = []
        self.sent = []
        self.completed = []
        self.cancelled = False
        self.stopped = False

    def poll(self):
        n = len(self.chunks)
        if self.cancelled or n < self.next_check or (self.job and not self.job.done()):
            return
        speech = self.take["speech"]
        self.next_check = n + 8  # 96 ms chunks, no queued preview work
        if not any(speech[self.start:n]) and n - self.start >= 55:
            self.start = max(self.start, n - 4)
            return
        # Finish at a pause. Bound the cost of re-decoding continuous speech.
        pause = any(speech[self.start:n]) and not any(speech[n-4:n])
        end = n
        if not pause and n - self.start >= 55:
            end = min(range(n - 12, n), key=lambda i: self.take["level"][i]) + 1
        self.job = asyncio.create_task(self.update(end, pause or end != n or n - self.start >= 55))

    async def update(self, end, final):
        if self.cancelled or self.stopped or self.start == end:
            return
        try:
            v = self.voice
            async with v.decode_lock:
                samples = self.join(self.chunks[self.start:end])
                speech = await asyncio.to_thread(v._speech, samples)
                words = []
                if speech is not None:
                    words = (await asyncio.to_thread(v.parakeet.decode, speech)).split()
                    v.engine_used()
            if self.cancelled or not self.allowed():
                self.cancelled = True
                return
            # Reserve only a separate utterance, never a suffix of dictated text.
            phrase = " ".join(word.lower().strip(".,!?") for word in words)
            if not self.sent and phrase and any(command.startswith(phrase) for command in
                                              ("stop listening", "xbox stop listening")):
                if not final:
                    return
                if phrase in ("stop listening", "xbox stop listening"):
                    self.stopped = True
                    v.wake_enabled = False
                    v.reset_kws()
                    v.update_mic()
                    if v.take is self.take:
                        # Finish outside this job: finish() waits for the job.
                        v.spawn(v.stop_dictation())
                    return
            # A revision behind the cursor cannot safely be repaired with Backspace.
            # Stop on a persistent mismatch instead of replaying or skipping words.
            if words[:len(self.sent)] != self.sent:
                if final:
                    self.cancelled = True
                    v.broadcast("error", message="Live text changed. Review the last phrase.")
                    v.chime("cancel")
                return
            count = len(words)
            if not final:
                count = 0
                for a, b in zip(self.previous, words[:-1]):
                    if a != b:
                        break
                    count += 1
            self.previous = words
            if count > len(self.sent):
                prefix = " " if self.completed or self.sent else ""
                await v.type_text(prefix + " ".join(words[len(self.sent):count]))
                self.sent = words[:count]
            if final:
                self.completed.extend(words)
                self.previous, self.sent = [], []
                self.start = end
        except Exception:
            self.cancelled = True
            self.voice.broadcast("error", message="Live dictation stopped. Review typed text.")
            self.voice.chime("cancel")

    async def finish(self):
        if self.job:
            await self.job
        await self.update(len(self.chunks), True)
        if self.cancelled:
            return
        if self.completed and self.voice.dcfg["trailing_space"]:
            await self.voice.type_text(" ")
        self.voice.broadcast("dictation", text=" ".join(self.completed))


def adapt(data):
    if hashlib.sha256(data).hexdigest() != PIN:
        return None
    source = data.decode()
    def before(anchor, code):
        nonlocal source
        assert source.count(anchor) == 1
        source = source.replace(anchor, code + "\n" + anchor)

    before('            "dictating": self.recording is not None,', '''            "framefix_live": self.engine() == "parakeet",
            "framefix_decoding": bool(self.decoding),''')
    before('        self.notice.listening(mode)', '''        if (source in ("framefix", "right") and self.engine() == "parakeet"
                and (Path.home() / ".config/framefix/live-dictation").is_file()):
            self.take["live"] = LiveWords(self, self.recording, self.take, np.concatenate, ft_pinlock.allowed)''')
    before('            self._cut_piece(self.take)', '''            if "live" in self.take:
                self.take["live"].poll()
            else:''')
    source = source.replace('            self._cut_piece(self.take)', '                self._cut_piece(self.take)')
    before('        for piece in take["pieces"]:', '''        if "live" in take:
            take["live"].cancelled = True''')
    before('        if too_short:\n            log.info("dictation discarded:', '''        if "live" in take:
            if too_short:
                take["live"].cancelled = True
            else:
                await take["live"].finish()
                return''')
    return source


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    sys.argv, sys.path[0] = [str(path)], str(path.parent)
    source = adapt(path.read_bytes())
    if source is None:
        runpy.run_path(str(path), run_name="__main__")
    else:
        exec(compile(source, str(path), "exec"),
             {"__name__": "__main__", "__file__": str(path), "LiveWords": LiveWords})
