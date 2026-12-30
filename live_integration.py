"""Run inside the Frametop voice environment with simulated audio and typing."""
from pathlib import Path
import asyncio,sys
from unittest.mock import Mock,patch
import live_voice as live
root=Path.home()/'.local/share/frametop/releases/current/voice'
sys.path[:0]=[str(root),str(root/'test')]
import test_daemon as tests
daemon=root/'ft-voiced'
env=vars(tests.fv)
env['LiveWords']=live.LiveWords
exec(compile(live.adapt(daemon.read_bytes()),str(daemon),'exec'),env)
async def run():
    t=tests.Recording()
    v=t.daemon()
    v.engine=lambda:'parakeet'
    v.engine_used=lambda:None
    v._speech=lambda samples:samples
    v.parakeet=Mock()
    v.parakeet.decode.side_effect=['Sample text','Sample text now','Sample text now.']
    v.decode_lock=asyncio.Lock()
    v.piece_vad=Mock()
    v.piece_vad.empty.return_value=True
    v.piece_vad.is_speech_detected.return_value=True
    with patch.object(Path,'is_file',return_value=True),patch.object(tests.fv.ft_pinlock,'allowed',return_value=True),patch.object(tests.fv,'feed_vad'):
        v.start_dictation('framefix')
        for i in range(17):
            v.on_audio(v.chunk)
            if v.take['live'].job:
                await v.take['live'].job
        assert ''.join(v.typed)=='Sample text'
        await v.toggle_dictation('right')
        assert ''.join(v.typed)=='Sample text now. '
    print('Voice adapter start, partial output and right stop passed')
asyncio.run(run())
