"""What the sheet adds to the look of the house."""

from sigil import kit
from sigil.elements import rule

STYLESHEET = [kit.STYLESHEET, rule(".content", gap=44), rule(".caption", font_size=11.5), rule(".code", font_size=11), rule(".well", padding=14)]
