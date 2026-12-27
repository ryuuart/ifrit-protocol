"""The house's look, and what this sheet adds to it."""

from sigil import kit
from sigil.elements import rule

STYLESHEET = [kit.STYLESHEET, rule(".code", font_size=10.5, overflow_wrap="anywhere"), rule(".wrong", color=kit.PALETTE.warm)]
