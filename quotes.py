import random

# Short quotes about habits and small steps, shown on the home page after logging out.
QUOTES = [
    ("We are what we repeatedly do. Excellence, then, is not an act, but a habit.", "Will Durant"),
    ("Motivation is what gets you started. Habit is what keeps you going.", "Jim Ryun"),
    ("Success is the sum of small efforts, repeated day in and day out.", "Robert Collier"),
    ("A journey of a thousand miles begins with a single step.", "Lao Tzu"),
    ("Small deeds done are better than great deeds planned.", "Peter Marshall"),
    ("It does not matter how slowly you go as long as you do not stop.", "Confucius"),
    ("Every action you take is a vote for the type of person you wish to become.", "James Clear"),
]


def random_quote_index():
    return random.randrange(len(QUOTES))
