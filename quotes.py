import random

# Short quotes about habits and small steps, shown on the goodbye page after logging out.
# New quotes go at the end, so the numbers of the existing ones don't change.
QUOTES = [
    ("We are what we repeatedly do. Excellence, then, is not an act, but a habit.", "Will Durant"),
    ("Motivation is what gets you started. Habit is what keeps you going.", "Jim Ryun"),
    ("Success is the sum of small efforts, repeated day in and day out.", "Robert Collier"),
    ("A journey of a thousand miles begins with a single step.", "Lao Tzu"),
    ("Small deeds done are better than great deeds planned.", "Peter Marshall"),
    ("It does not matter how slowly you go as long as you do not stop.", "Confucius"),
    ("Every action you take is a vote for the type of person you wish to become.", "James Clear"),
    ("You do not rise to the level of your goals. You fall to the level of your systems.", "James Clear"),
    ("The secret of getting ahead is getting started.", "Mark Twain"),
    ("Well begun is half done.", "Aristotle"),
    ("The man who moves a mountain begins by carrying away small stones.", "Confucius"),
    ("The best time to plant a tree was 20 years ago. The second best time is now.", "Chinese proverb"),
    ("Little by little, one travels far.", "Spanish proverb"),
    ("Fall seven times, stand up eight.", "Japanese proverb"),
    ("Don't watch the clock; do what it does. Keep going.", "Sam Levenson"),
    ("First forget inspiration. Habit is more dependable.", "Octavia E. Butler"),
    ("Habits change into character.", "Ovid"),
    ("Rome wasn't built in a day.", "Proverb"),
    ("Nothing will work unless you do.", "Maya Angelou"),
]


def random_quote_index():
    return random.randrange(len(QUOTES))
