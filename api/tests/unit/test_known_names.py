"""Checks our dictionary against a published list of names for sugar."""

from app.config import DICTIONARY_DIR
from app.pipeline.detect import build_detector
from app.pipeline.run import scan_text

# "61 Names for Sugar", from SugarScience at the University of California, San
# Francisco: https://sugarscience.ucsf.edu/hidden-in-plain-sight/
PUBLISHED_NAMES = """
Agave nectar, Barbados sugar, Barley malt, Barley malt syrup, Beet sugar,
Brown sugar, Buttered syrup, Cane juice, Cane juice crystals, Cane sugar,
Caramel, Carob syrup, Castor sugar, Coconut palm sugar, Coconut sugar,
Confectioner's sugar, Corn sweetener, Corn syrup, Corn syrup solids,
Date sugar, Dehydrated cane juice, Demerara sugar, Dextrin, Dextrose,
Evaporated cane juice, Free-flowing brown sugars, Fructose, Fruit juice,
Fruit juice concentrate, Glucose, Glucose solids, Golden sugar, Golden syrup,
Grape sugar, HFCS (High-Fructose Corn Syrup), Honey, Icing sugar, Invert sugar,
Malt syrup, Maltodextrin, Maltol, Maltose, Mannose, Maple syrup, Molasses,
Muscovado, Palm sugar, Panocha, Powdered sugar, Raw sugar, Refiner's syrup,
Rice syrup, Saccharose, Sorghum Syrup, Sucrose, Sugar (granulated),
Sweet Sorghum, Syrup, Treacle, Turbinado sugar, Yellow sugar
"""

# Maltol is a flavouring that smells of caramel. It isn't a sugar.
LEFT_OUT = ["Maltol"]


def test_every_published_name_is_found():
    detector = build_detector(DICTIONARY_DIR)
    names = " ".join(PUBLISHED_NAMES.split()).split(", ")

    missed = [name for name in names if not scan_text(name, detector).matches]

    assert len(names) == 61
    assert missed == LEFT_OUT
