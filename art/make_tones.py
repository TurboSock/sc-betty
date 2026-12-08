"""Original synth warning tones for the public download (missile.wav, lock.wav).
Two-tone warble, phase-continuous so the files loop seamlessly. 48 kHz stereo 16-bit."""
import os, wave
import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public_sounds")

def warble(f_hi, f_lo, step_s, steps, peak=0.10):
    # each step holds a whole number of cycles -> phase ends at 0 -> perfect loop
    freqs = np.concatenate([np.full(int(SR * step_s), f_hi if i % 2 == 0 else f_lo) for i in range(steps)])
    phase = 2 * np.pi * np.cumsum(freqs) / SR
    x = np.sin(phase) + 0.30 * np.sin(3 * phase) + 0.12 * np.sin(5 * phase)   # soft, slightly buzzy
    return x / np.abs(x).max() * peak

def save(name, x):
    s = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    st = np.repeat(s[:, None], 2, axis=1)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

os.makedirs(OUT, exist_ok=True)
save("missile.wav", warble(575, 425, 0.08, 56))   # fast warble: missile inbound
save("lock.wav", warble(580, 420, 0.25, 18))      # slow warble: someone has a lock
print("written to", OUT)
