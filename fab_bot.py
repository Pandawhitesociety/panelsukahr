import asyncio
import math
import time
from highrise import BaseBot, Position, User
from highrise.models import SessionMetadata

BOT_NAME = "FAB_BOT"
WS_ENDPOINT = "wss://production-portal-refb.sukarise.ru/web/botapi"
ROOM_ID = "room-f92a3aeb8054d213"
BOT_TOKEN = "PEGA_AQUI_TU_TOKEN_SRBOT"
ADMINS = []

TELEPORTS = []
AUTOTELES = []

WELCOME_ON_JOIN = True
WELCOME_JOIN_MSG = "¡Bienvenido/a @{user} a la sala! Usa !ayuda para ver comandos."
WELCOME_JOIN_MODE = "public"

WELCOME_LOOP_ENABLED = False
WELCOME_LOOP_MSG = "¡Bienvenidos todos! Disfruten la sala y usen !tps para ver los teleports."
WELCOME_LOOP_SECONDS = 60

SPAM_ENABLED = False
SPAM_MESSAGES = [
  "¡Recuerda seguir las reglas de la sala y divertirte!"
]
SPAM_SECONDS = 30

GOLD_MAP = {
    1: "gold_bar_1",
    5: "gold_bar_5",
    10: "gold_bar_10",
    50: "gold_bar_50",
    100: "gold_bar_100",
    500: "gold_bar_500",
    1000: "gold_bar_1k",
    5000: "gold_bar_5000",
    10000: "gold_bar_10k",
}


class HighriseControlBot(BaseBot):
    def __init__(self):
        super().__init__()
        self.owner_id = None
        self.bot_id = None
        self.autotele_cooldown = {}

    def is_admin(self, user: User) -> bool:
        if self.owner_id and user.id == self.owner_id:
            return True
        return user.username.lower() in [a.lower() for a in ADMINS]

    async def on_start(self, session_metadata: SessionMetadata) -> None:
        self.owner_id = session_metadata.room_info.owner_id
        self.bot_id = session_metadata.user_id
        print(f"[{BOT_NAME}] Conectado a {session_metadata.room_info.room_name}")
        asyncio.create_task(self.welcome_loop_task())
        asyncio.create_task(self.spam_loop_task())

    async def welcome_loop_task(self):
        while True:
            await asyncio.sleep(WELCOME_LOOP_SECONDS)
            if WELCOME_LOOP_ENABLED and WELCOME_LOOP_MSG:
                try:
                    await self.highrise.chat(WELCOME_LOOP_MSG)
                except Exception as e:
                    print(f"[Loop Bienvenida Error] {e}")

    async def spam_loop_task(self):
        idx = 0
        while True:
            await asyncio.sleep(SPAM_SECONDS)
            if SPAM_ENABLED and SPAM_MESSAGES:
                msg = SPAM_MESSAGES[idx % len(SPAM_MESSAGES)]
                idx += 1
                try:
                    await self.highrise.chat(msg)
                except Exception as e:
                    print(f"[Spam Error] {e}")

    async def on_user_join(self, user: User, position: Position) -> None:
        if WELCOME_ON_JOIN and user.id != self.bot_id:
            msg = WELCOME_JOIN_MSG.replace("{user}", user.username)
            if WELCOME_JOIN_MODE == "whisper":
                await self.highrise.send_whisper(user.id, msg)
            else:
                await self.highrise.chat(msg)

    async def on_user_move(self, user: User, pos: Position) -> None:
        if not isinstance(pos, Position) or user.id == self.bot_id:
            return
        now = time.time()
        if now - self.autotele_cooldown.get(user.id, 0) < 2.5:
            return
        for rule in AUTOTELES:
            if not rule.get("enabled", True):
                continue
            dist = math.sqrt((pos.x - rule["fromX"]) ** 2 + (pos.y - rule["fromY"]) ** 2 + (pos.z - rule["fromZ"]) ** 2)
            if dist <= rule.get("radius", 1.5):
                self.autotele_cooldown[user.id] = now
                dest = Position(rule["toX"], rule["toY"], rule["toZ"], rule.get("facing", "FrontRight"))
                await self.highrise.teleport(user.id, dest)
                break

    async def on_chat(self, user: User, message: str) -> None:
        global WELCOME_LOOP_ENABLED, SPAM_ENABLED
        parts = message.strip().split()
        if not parts:
            return
        cmd = parts[0].lower()

        if cmd == "!hola":
            await self.highrise.chat(f"¡Hola @{user.username}! Soy {BOT_NAME}.")
        elif cmd == "!tp" and len(parts) > 1:
            tp = next((t for t in TELEPORTS if t["name"].lower() == parts[1].lower()), None)
            if tp:
                await self.highrise.teleport(user.id, Position(tp["x"], tp["y"], tp["z"], tp["facing"]))

        if not self.is_admin(user):
            return

        if cmd == "!summon" and len(parts) > 1:
            target_name = parts[1].lstrip("@").lower()
            room_users, _ = await self.highrise.get_room_users()
            caller_pos = next((p for u, p in room_users if u.id == user.id), None)
            target_user = next((u for u, _ in room_users if u.username.lower() == target_name), None)
            if caller_pos and target_user and isinstance(caller_pos, Position):
                await self.highrise.teleport(target_user.id, caller_pos)
                await self.highrise.chat(f"@{target_user.username} invocado con !summon.")

        elif cmd == "!tip" and len(parts) >= 3:
            target_name = parts[1].lstrip("@").lower()
            amount = int(parts[2])
            bar = GOLD_MAP.get(amount)
            if bar:
                room_users, _ = await self.highrise.get_room_users()
                target_user = next((u for u, _ in room_users if u.username.lower() == target_name), None)
                if target_user:
                    await self.highrise.tip_user(target_user.id, bar)

        elif cmd == "!boost":
            qty = int(parts[1]) if len(parts) > 1 else 1
            await self.highrise.buy_room_boost("bot_wallet_only", qty)
            await self.highrise.chat(f"Boost de sala x{qty} comprado.")

        elif cmd == "!spam" and len(parts) > 1:
            SPAM_ENABLED = parts[1].lower() == "on"

        elif cmd == "!bienvenida" and len(parts) > 1:
            WELCOME_LOOP_ENABLED = parts[1].lower() == "on"


if __name__ == "__main__":
    # Ejecutar con: highrise nombre_archivo:HighriseControlBot <ROOM_ID> <BOT_TOKEN>
    print(f"Usa: highrise bot_highrise:HighriseControlBot {ROOM_ID} {BOT_TOKEN}")
