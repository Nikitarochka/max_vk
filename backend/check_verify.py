from fastapi import HTTPException

from app.api.deps import verify_bot_token
from app.config import get_settings

try:
    verify_bot_token(settings=get_settings(), x_max_bot_token="local-demo")
    print('ok')
except HTTPException as exc:
    print('error', exc)
