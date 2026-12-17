"""Make short voice samples so the owner can compare narrators (not used for posts)."""
import subprocess, soundfile as sf
from kokoro import KPipeline

TEXT = ("A grey heron is far bigger. So why won't this coot back down? "
        "Coots defend their patch of water hard, even against bigger birds. "
        "Size alone doesn't decide a standoff. Nerve counts too.")
voices = {"us": ["am_michael", "am_fenrir", "am_adam"], "gb": ["bm_george", "bm_lewis", "bm_fable"]}
for lang, names in voices.items():
    pipe = KPipeline(lang_code="a" if lang == "us" else "b")
    for v in names:
        import numpy as np
        parts = [a for _, _, a in pipe(TEXT, voice=v, speed=1.0)]
        sf.write(f"samples/{v}.wav", np.concatenate(parts), 24000)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"samples/{v}.wav", "-b:a", "128k", f"samples/kokoro_{v}.mp3"], check=True)
# current voice for comparison
subprocess.run(f'echo "{TEXT}" | ./piper/piper --model voices/en_US-ljspeech-high.onnx --output_file samples/current.wav', shell=True, check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "samples/current.wav", "-b:a", "128k", "samples/current_piper_ljspeech.mp3"], check=True)
