from copy import deepcopy

FAKE_ANSWERS = {
    'mystery': 'I was in the library after dinner. I heard a clock chime, but I did not see who entered the study.',
    'kitchen': {
        'title': 'Practice Pantry Bowl',
        'ingredients': ['rice', 'tomato', 'spinach'],
        'steps': ['Prepare the ingredients.', 'Cook thoroughly.', 'Season and serve.'],
        'critic_score': 8,
        'reason': 'Balanced use of the supplied pantry ingredients.'
    },
    'quiz': {
        'question': 'Which planet is known as the Red Planet?',
        'options': ['Venus', 'Mars', 'Jupiter', 'Mercury'],
        'correct': 1,
        'explanation': 'Iron minerals on Mars give its surface a reddish appearance.'
    }
}

def fake_reply(game):
    if game not in FAKE_ANSWERS:
        raise KeyError(f'No practice-model answer is configured for {game}.')
    return deepcopy(FAKE_ANSWERS[game])
