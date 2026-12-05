def never_in(prompt, forbidden):
    """Raise if a protected value appears in a model prompt."""
    text=str(prompt).casefold()
    leaked=[str(value) for value in forbidden if value and str(value).casefold() in text]
    if leaked: raise AssertionError('Protected information was included in a model prompt.')
    return True
