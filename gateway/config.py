from shared.config import setting
import re
MIN_PASSWORD=10; MAX_PASSWORD=256; USERNAME_PATTERN=r'[A-Za-z0-9_]{3,20}'
RESERVED_NAMES={'admin','root','moderator','support','system','null','fuck','shit','bitch','asshole'}
COMMON_PASSWORDS={'password123','1234567890','qwertyuiop','letmein123','iloveyou123','welcome123'}
RESET_MINUTES=30; ACCESS_MINUTES=int(setting('ACCESS_MINUTES','15')); REFRESH_DAYS=int(setting('REFRESH_DAYS','7'))
LIMITS={'login':(5,900),'register':(10,3600),'forgot':(3,3600),'action':(30,60),'new_game':(10,3600),'leaderboard':(60,60)}
