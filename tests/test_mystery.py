import pytest
from mystery.engine import clean_question,search_files,public_case,build_interrogation_prompt,new_game,act

def test_question_length_and_control_characters():
    assert clean_question(' Where were you? ')=='Where were you?'
    with pytest.raises(ValueError): clean_question('')
    with pytest.raises(ValueError): clean_question('x'*241)
    with pytest.raises(ValueError): clean_question('hello\x01world')

def test_case_file_search_returns_passages():
    assert search_files('medical allergy')

def test_solution_markers_are_not_in_suspect_prompt():
    suspect=public_case()['suspects'][0]
    prompt=build_interrogation_prompt(suspect,'Where were you?')
    assert 'solution.json' not in prompt and 'killer_id=s2' not in prompt and 'weapon_id=w1' not in prompt

def test_accusation_pauses_and_requires_confirmation():
    state=new_game('test-player'); gid=state['game_id']
    pending=act(gid,'test-player','accuse',suspect='s2',weapon='w1')
    assert pending['confirmation_required'] is True
    assert pending['status']=='awaiting_confirmation'
    final=act(gid,'test-player','confirm_accusation')
    assert final['finished'] is True and final['won'] is True
