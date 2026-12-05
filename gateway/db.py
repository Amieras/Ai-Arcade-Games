from datetime import datetime,timezone
from sqlalchemy import create_engine,String,DateTime,ForeignKey,Index,func,Boolean,Integer,Text
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,sessionmaker
from sqlalchemy import event
from shared.config import setting
URL=setting('DATABASE_URL','sqlite:///./arcade_dev.db')
engine=create_engine(URL,connect_args={'check_same_thread':False} if URL.startswith('sqlite') else {},pool_pre_ping=True)
if URL.startswith('sqlite'):
    @event.listens_for(engine,'connect')
    def _sqlite_foreign_keys(dbapi_connection,connection_record):
        cursor=dbapi_connection.cursor(); cursor.execute('PRAGMA foreign_keys=ON'); cursor.close()
SessionLocal=sessionmaker(bind=engine,expire_on_commit=False)
def now(): return datetime.now(timezone.utc)
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__='users'
    id:Mapped[int]=mapped_column(primary_key=True); email:Mapped[str]=mapped_column(String(254)); username:Mapped[str]=mapped_column(String(20)); game_id:Mapped[str]=mapped_column(String(12),unique=True)
    password_hash:Mapped[str]=mapped_column(String(255)); role:Mapped[str]=mapped_column(String(20),default='player'); token_version:Mapped[int]=mapped_column(Integer,default=0); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
Index('users_email_unique',func.lower(User.email),unique=True); Index('users_username_unique',func.lower(User.username),unique=True)
class ResetToken(Base):
    __tablename__='reset_tokens'; token_hash:Mapped[str]=mapped_column(String(64),primary_key=True); user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE')); expires_at:Mapped[datetime]=mapped_column(DateTime(timezone=True)); used_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
class RefreshSession(Base):
    __tablename__='refresh_sessions'; token_hash:Mapped[str]=mapped_column(String(64),primary_key=True); user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE')); family:Mapped[str]=mapped_column(String(64)); expires_at:Mapped[datetime]=mapped_column(DateTime(timezone=True)); used_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
class PlayerSettings(Base):
    __tablename__='player_settings'; user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),primary_key=True); encrypted_key:Mapped[str|None]=mapped_column(Text,nullable=True); provider:Mapped[str]=mapped_column(String(30),default='openai'); model:Mapped[str]=mapped_column(String(100),default='gpt-4.1-mini')
class Result(Base):
    __tablename__='results'; id:Mapped[int]=mapped_column(primary_key=True); user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE')); game:Mapped[str]=mapped_column(String(20)); game_ref:Mapped[str]=mapped_column(String(64),unique=True); outcome:Mapped[str]=mapped_column(String(20)); points:Mapped[int]=mapped_column(Integer,default=0); effort:Mapped[int]=mapped_column(Integer,default=0); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
