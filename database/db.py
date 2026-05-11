# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import logging
import motor.motor_asyncio
from config import DB_NAME, DB_URI

logger = logging.getLogger(__name__)

class Database:
    
    def __init__(self, uri, database_name):
        logger.info(f"Connecting to MongoDB database: '{database_name}'...")
        self._client = motor.motor_asyncio.AsyncIOMotorClient(
            uri,
            tls=True,
            tlsAllowInvalidCertificates=True,
            serverSelectionTimeoutMS=10000
        )
        self.db = self._client[database_name]
        self.col = self.db.users
        logger.info("MongoDB client initialized.")

    def new_user(self, id, name):
        return dict(
            id = id,
            name = name,
            session = None,
            api_id = None,
            api_hash = None,
            brand_name = None,
            custom_caption = None,
            thumbnail = None,
        )
    
    async def add_user(self, id, name):
        user = self.new_user(id, name)
        await self.col.insert_one(user)
        logger.info(f"New user added: ID={id}, Name={name}")
    
    async def is_user_exist(self, id):
        try:
            user = await self.col.find_one({'id': int(id)})
            return bool(user)
        except Exception as e:
            logger.error(f"DB ERROR in is_user_exist(id={id}): {e}")
            logger.error("⚠️  Cannot reach MongoDB Atlas. Make sure:\n"
                         "  1. Your cluster is fully deployed (check Atlas dashboard)\n"
                         "  2. Network Access in Atlas allows 0.0.0.0/0 (all IPs)\n"
                         "  3. Your DB_URI secret is correct")
            raise
    
    async def total_users_count(self):
        try:
            count = await self.col.count_documents({})
            return count
        except Exception as e:
            logger.error(f"DB ERROR in total_users_count: {e}")
            raise

    async def get_all_users(self):
        return self.col.find({})

    async def delete_user(self, user_id):
        await self.col.delete_many({'id': int(user_id)})
        logger.info(f"User deleted: ID={user_id}")

    async def set_session(self, id, session):
        await self.col.update_one({'id': int(id)}, {'$set': {'session': session}})
        logger.info(f"Session set for user ID={id}")

    async def get_session(self, id):
        try:
            user = await self.col.find_one({'id': int(id)})
            return user.get('session')
        except Exception as e:
            logger.error(f"DB ERROR in get_session(id={id}): {e}")
            raise

    async def set_api_id(self, id, api_id):
        await self.col.update_one({'id': int(id)}, {'$set': {'api_id': api_id}})

    async def get_api_id(self, id):
        try:
            user = await self.col.find_one({'id': int(id)})
            return user.get('api_id')
        except Exception as e:
            logger.error(f"DB ERROR in get_api_id(id={id}): {e}")
            raise

    async def set_api_hash(self, id, api_hash):
        await self.col.update_one({'id': int(id)}, {'$set': {'api_hash': api_hash}})

    async def get_api_hash(self, id):
        try:
            user = await self.col.find_one({'id': int(id)})
            return user.get('api_hash')
        except Exception as e:
            logger.error(f"DB ERROR in get_api_hash(id={id}): {e}")
            raise

    # ── Brand Name (Extracted By) ─────────────────────────────────────────────
    async def set_brand_name(self, id, brand_name):
        await self.col.update_one({'id': int(id)}, {'$set': {'brand_name': brand_name}})

    async def get_brand_name(self, id):
        user = await self.col.find_one({'id': int(id)})
        return user.get('brand_name') if user else None

    # ── Custom Caption ────────────────────────────────────────────────────────
    async def set_custom_caption(self, id, caption):
        await self.col.update_one({'id': int(id)}, {'$set': {'custom_caption': caption}})

    async def get_custom_caption(self, id):
        user = await self.col.find_one({'id': int(id)})
        return user.get('custom_caption') if user else None

    # ── Custom Thumbnail (file_id) ────────────────────────────────────────────
    async def set_thumbnail(self, id, file_id):
        await self.col.update_one({'id': int(id)}, {'$set': {'thumbnail': file_id}})

    async def get_thumbnail(self, id):
        user = await self.col.find_one({'id': int(id)})
        return user.get('thumbnail') if user else None


db = Database(DB_URI, "TechVJDemoBot")

# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01
