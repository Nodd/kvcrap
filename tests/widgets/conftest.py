import sys
import types

# src/crapette/images/png/ is gitignored, so card_data.py fails at import time
# when attempting to load card-base.png via Kivy CoreImage.
if "crapette.images.card_data" not in sys.modules:
    card_data = types.ModuleType("crapette.images.card_data")
    card_data.CARD_IMG = types.SimpleNamespace(
        SIZE=(100, 140),
        WIDTH=100,
        HEIGHT=140,
        RATIO=100 / 140,
        OFFSET_FACTOR=0.2,
    )
    card_data.card2img = lambda _card: ""
    sys.modules["crapette.images.card_data"] = card_data
