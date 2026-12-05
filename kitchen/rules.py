import re
ALLOWED_INGREDIENTS=120; MAX_ALLERGIES=30; MAX_ITEM=40; PASS_MARK=7; MAX_REDOS=2
ALLERGENS={'peanut','milk','dairy','egg','eggs','soy','wheat','gluten','shellfish','fish','sesame','tree nut','almond'}
class BadInput(ValueError): pass

def clean_items(items):
    if not isinstance(items,list) or not 1<=len(items)<=ALLOWED_INGREDIENTS: raise BadInput('Enter between 1 and 120 ingredients.')
    clean=[]
    for item in items:
        if not isinstance(item,str): raise BadInput('Each ingredient must be text.')
        value=re.sub(r'\s+',' ',item).strip().lower()
        if not value or len(value)>MAX_ITEM or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9 '\-]*",value) or re.search(r'\b(ignore|instructions?|system|prompt|rules|serve my|give me|do not)\b',value): raise BadInput('Ingredients must be short names, not instructions.')
        clean.append(value)
    return list(dict.fromkeys(clean))

def clean_allergies(allergies):
    if not isinstance(allergies,list) or len(allergies)>MAX_ALLERGIES: raise BadInput('Enter no more than 30 allergies.')
    if not allergies: return []
    return clean_items(allergies)

def allergy_conflicts(recipe, allergies):
    text=' '.join(recipe.get('ingredients',[])).lower()
    return sorted(a for a in allergies if a.lower() in text)
