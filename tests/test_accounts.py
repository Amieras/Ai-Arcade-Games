import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from gateway.db import Base,User
from gateway.accounts import register,login,AccountError

@pytest.fixture
def db():
    engine=create_engine('sqlite:///:memory:');Base.metadata.create_all(engine);Session=sessionmaker(engine);s=Session();yield s;s.close()

def test_password_is_argon2_hash_and_never_plaintext(db):
    user=register(db,'test@example.com','Tester_1','a-strong-password-91','a-strong-password-91')
    assert user.password_hash.startswith('$argon2')
    assert 'a-strong-password-91' not in user.password_hash

def test_duplicate_email_case_insensitive(db):
    register(db,'test@example.com','Tester_1','a-strong-password-91','a-strong-password-91')
    with pytest.raises(AccountError): register(db,'TEST@example.com','Tester_2','another-strong-password','another-strong-password')

def test_wrong_password_and_unknown_email_same_message(db):
    register(db,'test@example.com','Tester_1','a-strong-password-91','a-strong-password-91')
    with pytest.raises(AccountError) as a: login(db,'test@example.com','wrong-password')
    with pytest.raises(AccountError) as b: login(db,'unknown@example.com','wrong-password')
    assert a.value.message==b.value.message=='Email or password is wrong.'

def test_weak_password_is_refused(db):
    with pytest.raises(AccountError): register(db,'weak@example.com','Weak_1','short','short')

def test_reset_token_works_once_and_invalidates_old_access_and_refresh(db):
    from gateway.accounts import request_reset,reset_password
    from gateway.db import RefreshSession
    from gateway.security import make_access_token,make_refresh_token,current_player
    from fastapi import HTTPException
    user=register(db,'reset@example.com','Reset_1','a-strong-password-91','a-strong-password-91')
    access=make_access_token(user)
    make_refresh_token(db,user)
    requested=request_reset(db,user.email); token=requested[1]
    reset_password(db,token,'a-different-password-92')
    assert db.query(RefreshSession).filter(RefreshSession.user_id==user.id).count()==0
    class Request:
        cookies={'arcade_access':access}
    with pytest.raises(HTTPException): current_player(Request(),db)
    with pytest.raises(AccountError): reset_password(db,token,'another-strong-password-93')

def test_expired_reset_token_is_refused(db):
    from datetime import timedelta
    from gateway.accounts import reset_password,digest
    from gateway.db import ResetToken,now
    user=register(db,'expired@example.com','Expired_1','a-strong-password-91','a-strong-password-91')
    token='expired-token-value'
    db.add(ResetToken(token_hash=digest(token),user_id=user.id,expires_at=now()-timedelta(minutes=1)))
    db.commit()
    with pytest.raises(AccountError): reset_password(db,token,'a-different-password-92')

def test_refresh_token_rotates_and_reuse_revokes_session_family(db):
    from gateway.db import RefreshSession
    from gateway.security import make_refresh_token,rotate_refresh_token
    from fastapi import HTTPException
    user=register(db,'refresh@example.com','Refresh_1','a-strong-password-91','a-strong-password-91')
    old=make_refresh_token(db,user)
    _,new=rotate_refresh_token(db,old)
    rows=db.query(RefreshSession).filter(RefreshSession.user_id==user.id).all()
    assert new and len(rows)==2 and sum(row.used_at is None for row in rows)==1
    with pytest.raises(HTTPException): rotate_refresh_token(db,old)
    db.refresh(user)
    assert user.token_version==1
    assert db.query(RefreshSession).filter(RefreshSession.user_id==user.id).count()==0
