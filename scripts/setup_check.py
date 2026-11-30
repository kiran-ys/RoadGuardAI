"""Phase 1 check: confirms every teammate's environment is ready."""
import importlib, sys
ok = True
print(f"Python {sys.version.split()[0]}")
for mod in ("ultralytics", "torch", "flask", "cv2", "numpy", "PIL", "yaml", "pandas", "matplotlib"):
    try:
        m = importlib.import_module(mod); print(f"  OK  {mod} {getattr(m, '__version__', '')}")
    except ImportError:
        print(f"  MISSING  {mod}"); ok = False
try:
    import torch
    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"Training device available: {dev}")
except ImportError:
    pass
print("Environment ready ✅" if ok else "Run: pip install -r requirements.txt")
sys.exit(0 if ok else 1)
