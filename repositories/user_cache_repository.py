import json
from core.redis import redis_client

class UserCacheRepository:
    @staticmethod
    async def get_user(user_uuid: str):
        user_data = await redis_client.get(f"user:{user_uuid}")
        if not user_data:
            return None
        return json.loads(user_data)
    
    @staticmethod
    async def set_user(user_uuid: str, user_data: dict, expire: int = 600):
        await redis_client.set(f"user:{user_uuid}", json.dumps(user_data), ex=expire)
        
    @staticmethod
    async def delete_user(user_uuid: str):
        await redis_client.delete(f"user:{user_uuid}")