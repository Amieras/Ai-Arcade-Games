from sqlalchemy import select,func
from gateway.db import Result,User
GAMES=('mystery','kitchen','quiz'); BOARD_SIZE=10; CACHE_SECONDS=30
RANKING={'mystery':'Most cases solved, then fewest questions used.','kitchen':'Highest critic score for served dishes, then fewest redos.','quiz':'Most total points, then most finished games.'}
def record_result(db,user_id,game,game_ref,outcome,points=0,effort=0):
    if game not in GAMES: return False
    if db.scalar(select(Result).where(Result.game_ref==game_ref)): return False
    db.add(Result(user_id=user_id,game=game,game_ref=game_ref,outcome=outcome,points=points,effort=effort)); db.commit(); return True

def board(db,game,player_id):
    rows=db.execute(select(User.id,User.username,User.game_id,func.count(Result.id).label('games'),func.sum(Result.points).label('points'),func.sum(Result.effort).label('effort')).join(Result,Result.user_id==User.id).where(Result.game==game).group_by(User.id)).all()
    def key(r):
        if game=='mystery': return (-sum(1 for x in db.scalars(select(Result).where(Result.game==game,Result.user_id==r.id,Result.outcome=='won'))),r.effort or 0)
        if game=='kitchen': return (-(r.points or 0),r.effort or 0)
        return (-(r.points or 0),-(r.games or 0))
    rows=sorted(rows,key=key); top=rows[:BOARD_SIZE]; own=next((i+1 for i,r in enumerate(rows) if r.id==player_id),None)
    return {'game':game,'ranking_rule':RANKING[game],'top10':[{'rank':i+1,'username':r.username,'game_id':r.game_id,'points':r.points or 0,'games':r.games} for i,r in enumerate(top)],'my_rank':own}
