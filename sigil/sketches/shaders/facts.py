"""What the program is told: where the dial lies and when, what it is of, and the tables of colour. Edit these first."""

LATITUDE = 50.35     # degrees north. It turns the style, every hour line and the sun, and is cut into the brass.
LONGITUDE = -3.58    # degrees east. The noon of each town goes by it.
SEASON = 13.5        # how far north of the equator the sun stands, in degrees: 23.4 at midsummer, 0 at the equinoxes
HOUR = 16.4          # by the sun, in the still pictures
SUN_WIDE = 0.53      # across, in degrees
SUN_INK = "#ffd6a0"
BRASS = "#e2b469"
COPPER, SILVER = "#e08a68", "#dcdcd8"
STONE = "#a8a196"

# How far east of Greenwich each lies, in degrees.
TOWNS = {"Boston": -71.1, "Barbados": -59.6, "Rome": 12.5, "Jerusalem": 35.2, "Isfahan": 51.7, "Madras": 80.3}

# Sixteen colours each, from the horizon to overhead, mixed between those that stand here.
SKIES = {
    "GREY": [("#dcdedd", 0), ("#b9bbbc", 0.35), ("#777c80", 0.7), ("#3f4448", 1)],
    "EVENING": [("#ffcf9a", 0), ("#f7c8a2", 0.12), ("#dcc0b2", 0.24), ("#9db3c6", 0.42), ("#5a8cba", 0.68), ("#2c5c98", 1)],
    "DAWN": [("#ffb39c", 0), ("#f3a7a6", 0.14), ("#cf9fb4", 0.3), ("#8f8dba", 0.5), ("#4f5f9c", 0.75), ("#232f66", 1)],
}

SHADE = 5            # how far the fourth chart is moved along its table
SWAP_EVERY = 1.2     # the seconds the live chart keeps a table
LOW, HIGH = 0.42, 0.66      # the part of the wear that the brass comes in over, once it is stretched
