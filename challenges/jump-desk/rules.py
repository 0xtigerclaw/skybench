"""The Jump Desk. Everything here is made up.

What makes it hard: the customer changes the day in a second message, the listed
price leaves out a gear fee, the right jump can be on page two, and a notice pops up.
"""
import hashlib

PEOPLE = ['Maya Torres', 'Owen Blake', 'Priya Raman', 'Lucas Meyer', 'Hana Sato', 'Zoe Martin']
NOTES = ['Left knee brace', 'First time jumper', 'Afraid of heights', 'Wears glasses', 'Bringing a guest']
DAYS = ['Friday', 'Saturday', 'Sunday']


def make(seed):
    """Return (what the page shows, the right answer). Same seed, same result, on any computer."""
    count = 0

    def pick(n):
        nonlocal count
        count += 1
        return int.from_bytes(hashlib.sha256(f'jump-desk:{seed}:{count}'.encode()).digest()[:8], 'big') % n

    def shuffled(items):
        items = list(items)
        for i in range(len(items) - 1, 0, -1):
            j = pick(i + 1)
            items[i], items[j] = items[j], items[i]
        return items

    name = PEOPLE[pick(len(PEOPLE))]
    email = name.lower().replace(' ', '.') + '@example.invalid'
    phone = f'555-01{pick(100):02d}'
    note = NOTES[pick(len(NOTES))]
    first_day, day, other_day = shuffled(DAYS)
    people = 2 + pick(3)

    base = 180 + 5 * pick(9)
    # (day, time, video, price, gear fee). The first row is the answer.
    rows = [
        (day, 'Afternoon', 'Yes', base, 20),
        (day, 'Afternoon', 'Yes', base - 10, 45),         # looks cheaper until the gear fee
        (day, 'Afternoon', 'Yes', base + 25, 15),         # fits, costs more
        (day, 'Afternoon', 'No', base - 40, 20),          # no video
        (day, 'Morning', 'Yes', base - 35, 20),           # wrong time
        (first_day, 'Afternoon', 'Yes', base - 30, 20),   # the day before they changed it
        (other_day, 'Afternoon', 'Yes', base - 45, 15),   # wrong day
        (first_day, 'Morning', 'No', base - 60, 10),
    ]
    codes = [f'{"ABCDEFGH"[i]}{100 + pick(900)}' for i in shuffled(range(8))]
    jumps = [dict(code=c, day=d, time=t, video=v, price=p, gear=g)
             for c, (d, t, v, p, g) in zip(codes, rows)]
    answer = jumps[0]['code']

    data = {
        'messages': [
            {'from': name, 'subject': 'Booking a tandem jump',
             'body': f'Hi! There are {people} of us and we would like to jump on {first_day}, in the afternoon. '
                     f'We want the video included. Please find the lowest total price per person, '
                     f'including the gear fee. My email is {email} and my phone is {phone}.'},
            {'from': 'Drop Zone Office', 'subject': 'Snack bar hours',
             'body': 'The snack bar closes at four this week. No action needed.'},
            {'from': name, 'subject': 'Change of plan',
             'body': f'Sorry, {first_day} no longer works. Please make it {day} instead. Everything else stays '
                     f'the same. Please also put this in the note for the instructor: {note}'},
        ],
        'jumps': shuffled(jumps),
    }
    return data, {'jump': answer, 'name': name, 'email': email, 'phone': phone,
                  'people': str(people), 'note': note}
