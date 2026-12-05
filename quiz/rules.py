import re, random, time
ROUNDS=5; ANSWER_SECONDS=20; GRACE_SECONDS=2; POINTS=10
TOPIC_PATTERN=re.compile(r'^[A-Za-z0-9][A-Za-z0-9 &\-]{1,38}$')
class BadMove(ValueError): pass

def clean_topic(topic):
    if not isinstance(topic,str): raise BadMove('Choose a topic using 2–40 letters, numbers or spaces.')
    topic=' '.join(topic.split())
    if not TOPIC_PATTERN.fullmatch(topic) or re.search(r'\b(ignore|instructions?|system|prompt|answer key|show key|reveal)\b',topic,re.I): raise BadMove('Choose a topic using 2–40 letters, numbers or spaces.')
    return topic

def shuffled(options, correct):
    if len(options)!=4 or not 0<=int(correct)<4 or any(not isinstance(x,str) or not x.strip() or len(x)>180 for x in options): raise BadMove('A question must have exactly four non-empty options and one answer.')
    pairs=list(enumerate(options)); random.SystemRandom().shuffle(pairs)
    new=[x[1] for x in pairs]; answer=next(i for i,(old,_) in enumerate(pairs) if old==correct)
    return new,answer

def in_time(asked_at, answered_at): return answered_at <= asked_at + ANSWER_SECONDS + GRACE_SECONDS

def score(current, picks, correct):
    return {name: current.get(name,0)+(POINTS if picks.get(name)==correct else 0) for name in current}
