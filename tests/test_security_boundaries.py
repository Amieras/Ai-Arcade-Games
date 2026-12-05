from shared.logs import clean_fields
from gateway.proxy import allowed

def test_secrets_are_removed_from_structured_logs():
    fields=clean_fields({'password':'secret','api_key':'dummy-key-value','player_id':'AR-123','input_tokens':123,'output_tokens':45})
    assert 'password' not in fields and 'api_key' not in fields and fields['player_id']=='AR-123' and fields['input_tokens']==123 and fields['output_tokens']==45

def test_gateway_allowlist_rejects_unlisted_paths():
    assert allowed('mystery','games/abc/action')
    assert not allowed('mystery','admin/solution')
    assert not allowed('quiz','games/abc/answer-key')
