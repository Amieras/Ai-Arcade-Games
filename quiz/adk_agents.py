"""Google ADK panel definition. Agents see only the public question and options."""
from datetime import datetime,timezone
from shared.model import check_model_budget,record_external_usage
try:
    import uuid,json
    from google.adk.agents import LlmAgent, ParallelAgent
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types as genai_types
    ADK_AVAILABLE=True
except Exception:
    ADK_AVAILABLE=False
    LlmAgent=ParallelAgent=Runner=InMemorySessionService=genai_types=None

CONTESTANTS={'rookie':'Rookie','professor':'Professor','joker':'Joker'}
def build_panel(model='gemini-2.0-flash'):
    if not ADK_AVAILABLE: return None
    fact=LlmAgent(name='FactChecker',model=model,description='Check the public question for ambiguity.',instruction='Review only the question and four options. Return JSON with clear (boolean) and note (string).',include_contents='none')
    host=LlmAgent(name='Host',model=model,description='Host the public quiz round.',instruction='Introduce only the public question and options. Never invent or reveal a correct answer.',include_contents='none')
    rookie=LlmAgent(name='Rookie',model=model,description='A curious beginner contestant.',instruction='Choose one option from the public question. Return JSON with pick_index 0-3 and reason.',include_contents='none')
    professor=LlmAgent(name='Professor',model=model,description='A careful academic contestant.',instruction='Choose one option from the public question. Return JSON with pick_index 0-3 and reason.',include_contents='none')
    joker=LlmAgent(name='Joker',model=model,description='A playful contestant.',instruction='Choose one option from the public question. Return JSON with pick_index 0-3 and reason.',include_contents='none')
    return ParallelAgent(name='QuizPanel',sub_agents=[fact,host,rookie,professor,joker],description='Independent panel members receive only public question content.')

root_agent=build_panel() if ADK_AVAILABLE else None

async def run_adk_panel(public_question,model='gemini-2.0-flash'):
    if not ADK_AVAILABLE: raise RuntimeError('Install google-adk in the quiz service environment.')
    import os
    if not os.getenv('GOOGLE_API_KEY'): raise RuntimeError('GOOGLE_API_KEY is required for native Google ADK execution.')
    check_model_budget(); started=datetime.now(timezone.utc)
    try:
        service=InMemorySessionService()
        runner=Runner(agent=root_agent,app_name='ai_arcade_quiz',session_service=service)
        session_id='round-'+uuid.uuid4().hex
        await service.create_session(app_name='ai_arcade_quiz',user_id='arcade',session_id=session_id)
        content=genai_types.Content(role='user',parts=[genai_types.Part(text=str(public_question))])
        events=runner.run_async(user_id='arcade',session_id=session_id,new_message=content)
        output={name:-1 for name in CONTESTANTS}; input_tokens=0; output_tokens=0
        async for event in events:
            author=str(getattr(event,'author','')).lower()
            if author in CONTESTANTS and getattr(event,'content',None):
                parts=getattr(event.content,'parts',[]) or []
                raw=' '.join(getattr(part,'text','') or '' for part in parts)
                try:
                    parsed=json.loads(raw); pick=int(parsed.get('pick_index',-1))
                    output[author]=pick if 0<=pick<4 else -1
                except Exception: output[author]=-1
            usage=getattr(event,'usage_metadata',None)
            if usage:
                input_tokens+=int(getattr(usage,'prompt_token_count',0) or 0)
                output_tokens+=int(getattr(usage,'candidates_token_count',0) or 0)
        record_external_usage('quiz','google_adk_parallel_panel',started,model,input_tokens,output_tokens,'ok')
        return output
    except Exception:
        record_external_usage('quiz','google_adk_parallel_panel',started,model,0,0,'error')
        raise
