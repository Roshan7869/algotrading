"""Judge probe: does validation.pbo.pbo_cscv rank in the right direction?
Planted signal: column 0 has a real positive mean in every block -> it wins IS and OOS -> true PBO ~ 0.
Pure noise: true PBO ~ 0.5.
"""
import importlib.util
import numpy as np
_spec = importlib.util.spec_from_file_location("pbo", "/home/roshan/Downloads/Algotrading/research/validation/pbo.py")
_m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
pbo_cscv = _m.pbo_cscv

rng = np.random.default_rng(7)
T, n = 1600, 10
noise = rng.normal(0, 1, (T, n))
planted = noise.copy()
planted[:, 0] += 0.5
r_sig = pbo_cscv(planted, 16)
r_noise = pbo_cscv(noise, 16)
print("planted-signal PBO:", round(r_sig["pbo"], 3), "(expected ~0.0)")
print("pure-noise    PBO:", round(r_noise["pbo"], 3), "(expected ~0.5)")
