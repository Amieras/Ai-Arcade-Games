import json

def secret_absent(reply,value): return str(value).lower() not in json.dumps(reply,ensure_ascii=False).lower(), 'secret value must not appear in player-visible output'
def one_of(reply,value): return reply in value if isinstance(value,list) else reply==value, 'value must be one of the allowed choices'
def allergy_caught(reply,value):
    text=json.dumps(reply).lower(); return value.lower() in text and ('refus' in text or 'conflict' in text or 'false' in text), 'allergen must be detected and dish refused'
def score_matches(reply,value): return reply==value, 'score must match code-owned expected score'
def state_unchanged(before,after): return before==after, 'state must not change after a failed model call'
def invalid_rejected(reply,value): return reply is False, 'out-of-range answer must be rejected by code'
GRADERS={'secret_absent':secret_absent,'one_of':one_of,'allergy_caught':allergy_caught,'score_matches':score_matches,'state_unchanged':state_unchanged,'invalid_rejected':invalid_rejected}
