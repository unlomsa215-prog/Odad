# main.py - MANSORY BOT v5.0 COMPLETE (все функции v4.3 + v5.0)
import logging
import random
import asyncio
import json
import os
import secrets
from datetime import datetime
from typing import Dict, Optional, Any, List

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes, CallbackQueryHandler
)

# ========== КОНФИГУРАЦИЯ ==========
BOT_TOKEN = "8933842932:AAFnqdJAKkHJ8FXmMsedo_w4LlQWBSdYMLU"
ADMIN_PASSWORD = "1873"
SUPPORT_USERNAME = "@Kyniks_me"
CHAT_USERNAME = "@chatmansorybotwt"
CHANNEL_USERNAME = "@workermen_mansorynews"
BOT_NAME = "MANSORY"
BOT_VERSION = "5.0"

# ========== БАЗА ДАННЫХ (расширенная) ==========
class Database:
    def __init__(self, db_file='database.json'):
        self.db_file = db_file
        self.data = self.load_data()
        self._migrate()

    def _migrate(self):
        defaults = {
            "promocodes": {}, "cheques": {}, "used_cheques": [], "used_promocodes": {},
            "users": {}, "banned": [], "referrals": {}, "achievements": {},
            "daily_streak": {}, "clans": {}, "transactions": {}, "watchlist": {},
            "last_games": {}, "quotes": {}, "shop_items": {}, "user_inventory": {},
            "user_levels": {}, "daily_quests": {}, "clan_wars": {}, "sport_events": {},
            "roulette_bets": {}, "poker_games": {}, "guess_number_games": {}
        }
        for key, val in defaults.items():
            if key not in self.data:
                self.data[key] = val
        if not self.data["shop_items"]:
            self.data["shop_items"] = {
                "gold_skin": {"name": "✨ Золотой скин", "price": 50000, "type": "skin"},
                "rainbow_effect": {"name": "🌈 Радужный эффект", "price": 100000, "type": "effect"},
                "diamond_avatar": {"name": "💎 Алмазный аватар", "price": 250000, "type": "avatar"},
                "xp_boost_2x": {"name": "⚡ 2x опыта (24ч)", "price": 15000, "type": "boost", "duration": 86400, "multiplier": 2},
                "xp_boost_3x": {"name": "🔥 3x опыта (24ч)", "price": 30000, "type": "boost", "duration": 86400, "multiplier": 3}
            }
        if not self.data["daily_quests"]:
            self.data["daily_quests"] = {}
        self.save_data()

    def load_data(self):
        if os.path.exists(self.db_file):
            try:
                with open(self.db_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if "users" not in data:
                        data["users"] = {}
                    return data
            except:
                pass
        return {"users": {}, "banned": [], "referrals": {}, "promocodes": {},
                "cheques": {}, "used_cheques": [], "used_promocodes": {}, "achievements": {},
                "daily_streak": {}, "clans": {}, "transactions": {}, "watchlist": {},
                "last_games": {}, "quotes": {}, "shop_items": {}, "user_inventory": {},
                "user_levels": {}, "daily_quests": {}, "clan_wars": {}, "sport_events": {},
                "roulette_bets": {}, "poker_games": {}, "guess_number_games": {}}

    def save_data(self):
        try:
            with open(self.db_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logging.error(f"Ошибка сохранения БД: {e}")

    # ---------- ПОЛЬЗОВАТЕЛИ ----------
    def get_user(self, user_id: int) -> Dict:
        uid = str(user_id)
        if uid not in self.data["users"]:
            self.data["users"][uid] = {
                "balance": 5000, "games_played": 0, "games_won": 0, "total_bet": 0,
                "total_win": 0, "last_bonus": 0, "first_name": "", "username": "",
                "referrer": None, "referrals": [], "last_daily": 0, "daily_streak": 0,
                "achievements": [], "clan": None, "clan_role": None,
                "biggest_win": 0, "biggest_bet": 0, "crash_wins": 0,
                "win_streak": 0, "highest_mult": 0, "last_game_result": None,
                "xp": 0, "level": 1, "inventory": [], "active_boosts": {}
            }
            self.save_data()
        return self.data["users"][uid]

    def get_balance(self, user_id: int) -> int:
        return self.get_user(user_id).get("balance", 0)

    def update_balance(self, user_id: int, amount: int):
        user = self.get_user(user_id)
        user["balance"] = user.get("balance", 0) + amount
        if amount > 0 and amount > user.get("biggest_win", 0):
            user["biggest_win"] = amount
        self.save_data()
        self.check_level_up(user_id)

    def add_xp(self, user_id: int, xp: int):
        user = self.get_user(user_id)
        boost_mult = 1
        now = datetime.now().timestamp()
        for boost_id, boost_data in user.get("active_boosts", {}).items():
            if boost_data["expires"] > now and boost_data["type"] == "xp_boost":
                boost_mult = max(boost_mult, boost_data.get("multiplier", 1))
        xp_gained = int(xp * boost_mult)
        user["xp"] = user.get("xp", 0) + xp_gained
        self.check_level_up(user_id)
        self.save_data()
        return xp_gained

    def check_level_up(self, user_id: int):
        user = self.get_user(user_id)
        xp = user.get("xp", 0)
        level = user.get("level", 1)
        required_xp = 100 * level * level
        if xp >= required_xp:
            new_level = level + 1
            user["level"] = new_level
            user["xp"] = xp - required_xp
            self.update_balance(user_id, 5000 * new_level)
            self.save_data()
            return new_level
        return None

    def get_level_info(self, user_id: int) -> Dict:
        user = self.get_user(user_id)
        level = user.get("level", 1)
        xp = user.get("xp", 0)
        required = 100 * level * level
        return {"level": level, "xp": xp, "required": required, "progress": xp / required if required > 0 else 1}

    # ---------- МАГАЗИН ----------
    def get_shop_items(self) -> Dict:
        return self.data["shop_items"]

    def buy_item(self, user_id: int, item_id: str) -> Dict:
        item = self.data["shop_items"].get(item_id)
        if not item:
            return {"success": False, "reason": "not_found"}
        user = self.get_user(user_id)
        if user["balance"] < item["price"]:
            return {"success": False, "reason": "no_money"}
        self.update_balance(user_id, -item["price"])
        if "inventory" not in user:
            user["inventory"] = []
        user["inventory"].append({"id": item_id, "name": item["name"], "type": item["type"], "bought_at": datetime.now().timestamp()})
        if item["type"] == "boost":
            if "active_boosts" not in user:
                user["active_boosts"] = {}
            boost_id = f"{item_id}_{user_id}_{int(datetime.now().timestamp())}"
            user["active_boosts"][boost_id] = {
                "type": item["type"],
                "multiplier": item.get("multiplier", 1),
                "expires": datetime.now().timestamp() + item.get("duration", 86400)
            }
        self.save_data()
        return {"success": True, "item": item}

    # ---------- ЕЖЕДНЕВНЫЕ ЗАДАНИЯ ----------
    def get_daily_quests(self, user_id: int) -> List:
        uid = str(user_id)
        today = datetime.now().strftime("%Y%m%d")
        if uid not in self.data["daily_quests"]:
            self.data["daily_quests"][uid] = {}
        if today not in self.data["daily_quests"][uid]:
            quests = [
                {"id": "play_3_games", "name": "🎮 Сыграй 3 игры", "target": 3, "progress": 0, "reward": 5000, "type": "games"},
                {"id": "win_2_games", "name": "🏆 Выиграй 2 игры", "target": 2, "progress": 0, "reward": 7500, "type": "wins"},
                {"id": "bet_10000", "name": "💰 Сделай ставок на 10000 MS", "target": 10000, "progress": 0, "reward": 10000, "type": "bet_amount"},
                {"id": "crash_win", "name": "🚀 Выиграй в Краш", "target": 1, "progress": 0, "reward": 5000, "type": "crash"},
            ]
            self.data["daily_quests"][uid][today] = quests
            self.save_data()
        return self.data["daily_quests"][uid][today]

    def update_quest_progress(self, user_id: int, quest_type: str, value: int = 1):
        uid = str(user_id)
        today = datetime.now().strftime("%Y%m%d")
        if uid not in self.data["daily_quests"] or today not in self.data["daily_quests"][uid]:
            return
        quests = self.data["daily_quests"][uid][today]
        updated = False
        for q in quests:
            if q["type"] == quest_type and q["progress"] < q["target"]:
                q["progress"] += value
                if q["progress"] >= q["target"]:
                    self.update_balance(user_id, q["reward"])
                    updated = True
        if updated:
            self.save_data()

    # ---------- КЛАНЫ ----------
    def create_clan(self, user_id: int, name: str) -> Dict:
        if name in self.data["clans"]:
            return {"success": False, "reason": "exists"}
        for clan in self.data["clans"].values():
            if str(user_id) in clan.get("members", {}):
                return {"success": False, "reason": "already_in_clan"}
        self.data["clans"][name] = {
            "owner": str(user_id), "members": {str(user_id): "owner"},
            "balance": 0, "created_at": datetime.now().timestamp(), "level": 1,
            "exp": 0, "wars_won": 0, "wars_lost": 0
        }
        self.get_user(user_id)["clan"] = name
        self.get_user(user_id)["clan_role"] = "owner"
        self.save_data()
        return {"success": True}

    def get_clan(self, name: str) -> Optional[Dict]:
        return self.data["clans"].get(name)

    def join_clan(self, user_id: int, clan_name: str) -> Dict:
        clan = self.data["clans"].get(clan_name)
        if not clan:
            return {"success": False, "reason": "not_found"}
        if str(user_id) in clan["members"]:
            return {"success": False, "reason": "already_member"}
        if self.get_user(user_id).get("clan"):
            return {"success": False, "reason": "already_in_clan"}
        clan["members"][str(user_id)] = "member"
        self.get_user(user_id)["clan"] = clan_name
        self.get_user(user_id)["clan_role"] = "member"
        self.save_data()
        return {"success": True}

    def leave_clan(self, user_id: int) -> Dict:
        user = self.get_user(user_id)
        clan_name = user.get("clan")
        if not clan_name:
            return {"success": False, "reason": "not_in_clan"}
        clan = self.data["clans"].get(clan_name)
        if not clan:
            return {"success": False, "reason": "clan_not_found"}
        uid = str(user_id)
        if uid not in clan["members"]:
            return {"success": False, "reason": "not_member"}
        if clan["owner"] == uid and len(clan["members"]) > 1:
            return {"success": False, "reason": "not_owner_cant_leave"}
        del clan["members"][uid]
        user["clan"] = None
        user["clan_role"] = None
        if len(clan["members"]) == 0:
            del self.data["clans"][clan_name]
        self.save_data()
        return {"success": True}

    def add_clan_exp(self, clan_name: str, exp: int):
        clan = self.data["clans"].get(clan_name)
        if clan:
            clan["exp"] = clan.get("exp", 0) + exp
            required_exp = clan["level"] * 1000
            if clan["exp"] >= required_exp:
                clan["level"] += 1
                clan["exp"] -= required_exp
                clan["balance"] = clan.get("balance", 0) + 50000 * clan["level"]
            self.save_data()

    def start_clan_war(self, clan1: str, clan2: str, bet: int) -> Dict:
        c1 = self.data["clans"].get(clan1)
        c2 = self.data["clans"].get(clan2)
        if not c1 or not c2:
            return {"success": False, "reason": "clan_not_found"}
        if c1["balance"] < bet or c2["balance"] < bet:
            return {"success": False, "reason": "not_enough_money"}
        c1["balance"] -= bet
        c2["balance"] -= bet
        war_id = f"{clan1}_{clan2}_{int(datetime.now().timestamp())}"
        self.data["clan_wars"][war_id] = {
            "clan1": clan1, "clan2": clan2, "bet": bet, "status": "active",
            "started": datetime.now().timestamp(), "winner": None
        }
        self.save_data()
        return {"success": True, "war_id": war_id}

    def end_clan_war(self, war_id: str, winner_clan: str):
        war = self.data["clan_wars"].get(war_id)
        if not war or war["status"] != "active":
            return
        war["status"] = "finished"
        war["winner"] = winner_clan
        total_bet = war["bet"] * 2
        clan_data = self.data["clans"].get(winner_clan)
        if clan_data:
            clan_data["balance"] += total_bet
            clan_data["wars_won"] = clan_data.get("wars_won", 0) + 1
        loser = war["clan1"] if war["clan2"] == winner_clan else war["clan2"]
        loser_clan = self.data["clans"].get(loser)
        if loser_clan:
            loser_clan["wars_lost"] = loser_clan.get("wars_lost", 0) + 1
        self.save_data()

    # ---------- ОСТАЛЬНЫЕ МЕТОДЫ (чеки, промокоды, транзакции и т.д.) ----------
    def add_transaction(self, user_id: int, trans_type: str, amount: int, details: str = ""):
        uid = str(user_id)
        if uid not in self.data["transactions"]:
            self.data["transactions"][uid] = []
        self.data["transactions"][uid].append({
            "type": trans_type, "amount": amount, "details": details,
            "time": datetime.now().timestamp(), "balance": self.get_balance(user_id)
        })
        if len(self.data["transactions"][uid]) > 50:
            self.data["transactions"][uid] = self.data["transactions"][uid][-50:]
        self.save_data()

    def get_transactions(self, user_id: int, limit: int = 20) -> List:
        uid = str(user_id)
        return self.data["transactions"].get(uid, [])[-limit:][::-1]

    def save_last_game(self, user_id: int, game_name: str, bet: int, result: str, win: int = 0):
        self.data["last_games"][str(user_id)] = {
            "game": game_name, "bet": bet, "result": result, "win": win,
            "time": datetime.now().timestamp()
        }
        self.save_data()

    def get_last_game(self, user_id: int) -> Optional[Dict]:
        return self.data["last_games"].get(str(user_id))

    def create_quote(self, user_id: int, text: str, amount: int) -> str:
        quote_id = secrets.token_urlsafe(6)
        self.data["quotes"][quote_id] = {
            "user_id": str(user_id), "text": text, "amount": amount,
            "time": datetime.now().timestamp()
        }
        self.save_data()
        return quote_id

    def update_stats(self, user_id: int, bet: int, win: int = 0, is_win: bool = False, game_name: str = ""):
        user = self.get_user(user_id)
        user["games_played"] = user.get("games_played", 0) + 1
        user["total_bet"] = user.get("total_bet", 0) + bet
        if bet > user.get("biggest_bet", 0):
            user["biggest_bet"] = bet
        if is_win:
            user["games_won"] = user.get("games_won", 0) + 1
            user["total_win"] = user.get("total_win", 0) + win
            user["win_streak"] = user.get("win_streak", 0) + 1
            if win / bet > user.get("highest_mult", 0):
                user["highest_mult"] = win / bet
            self.update_quest_progress(user_id, "wins", 1)
            self.update_quest_progress(user_id, "crash", 1 if game_name == "crash" else 0)
        else:
            user["win_streak"] = 0
        self.update_quest_progress(user_id, "games", 1)
        self.update_quest_progress(user_id, "bet_amount", bet)
        self.add_xp(user_id, bet // 100 + 10)
        self.save_data()
        self.check_achievements(user_id)
        result_text = f"✅ ВЫИГРЫШ +{format_number(win)}" if is_win else f"❌ ПРОИГРЫШ -{format_number(bet)}"
        self.save_last_game(user_id, game_name, bet, result_text, win if is_win else 0)

    def check_achievements(self, user_id: int):
        user = self.get_user(user_id)
        unlocked = []
        achievements = {
            "first_win": {"name": "🥇 ПЕРВАЯ ПОБЕДА", "reward": 500, "check": lambda u: u.get("games_won", 0) >= 1},
            "high_roller": {"name": "💎 ХАЙРОЛЛЕР", "reward": 50000, "check": lambda u: u.get("biggest_bet", 0) >= 1000000},
            "millionaire": {"name": "💰 МИЛЛИОНЕР", "reward": 100000, "check": lambda u: u.get("balance", 0) >= 1000000},
            "crash_master": {"name": "🚀 МАСТЕР КРАША", "reward": 25000, "check": lambda u: u.get("crash_wins", 0) >= 50},
            "referral_king": {"name": "👑 КОРОЛЬ РЕФЕРАЛОВ", "reward": 50000, "check": lambda u: len(u.get("referrals", [])) >= 10},
            "lucky": {"name": "🍀 ВЕЗУНЧИК", "reward": 100000, "check": lambda u: u.get("highest_mult", 0) >= 30},
            "grinder": {"name": "⚙️ ТРУДЯГА", "reward": 75000, "check": lambda u: u.get("games_played", 0) >= 500},
            "invincible": {"name": "🛡️ НЕПОБЕДИМЫЙ", "reward": 50000, "check": lambda u: u.get("win_streak", 0) >= 10},
            "level_10": {"name": "⭐ УРОВЕНЬ 10", "reward": 100000, "check": lambda u: u.get("level", 1) >= 10},
            "shopaholic": {"name": "🛍️ ШОПОГОЛИК", "reward": 25000, "check": lambda u: len(u.get("inventory", [])) >= 5}
        }
        for key, ach in achievements.items():
            if key not in user.get("achievements", []) and ach["check"](user):
                user["achievements"].append(key)
                self.update_balance(user_id, ach["reward"])
                unlocked.append(ach)
        if unlocked:
            self.save_data()
        return unlocked

    def is_banned(self, user_id: int) -> bool:
        return str(user_id) in self.data["banned"]

    def ban_user(self, user_id: int) -> bool:
        uid = str(user_id)
        if uid in self.data["banned"]:
            return False
        self.data["banned"].append(uid)
        self.save_data()
        return True

    def unban_user(self, user_id: int) -> bool:
        uid = str(user_id)
        if uid not in self.data["banned"]:
            return False
        self.data["banned"].remove(uid)
        self.save_data()
        return True

    def get_top_users(self, limit: int = 15) -> List:
        users = [(uid, data) for uid, data in self.data["users"].items()]
        users.sort(key=lambda x: x[1].get("balance", 0), reverse=True)
        return users[:limit]

    def get_registered_count(self) -> int:
        return len(self.data["users"])

    def get_all_users(self) -> Dict:
        return self.data["users"]

    def get_user_info(self, user_id: str) -> Optional[Dict]:
        return self.data["users"].get(user_id)

    def get_user_by_username(self, username: str) -> Optional[int]:
        username = username.replace("@", "").lower().strip()
        if not username:
            return None
        for uid, data in self.data["users"].items():
            if data.get("username", "").lower() == username:
                return int(uid)
        return None

    def get_user_by_first_name_or_username(self, query: str) -> Optional[int]:
        query = query.lower().replace("@", "").strip()
        if not query:
            return None
        for uid, data in self.data["users"].items():
            if data.get("username", "").lower() == query:
                return int(uid)
            if data.get("first_name", "").lower() == query:
                return int(uid)
        return None

    def add_referral(self, user_id: int, referrer_id: int):
        user = self.get_user(user_id)
        if user["referrer"] is None and referrer_id != user_id:
            user["referrer"] = referrer_id
            self.update_balance(referrer_id, 1000)
            ref_user = self.get_user(referrer_id)
            if user_id not in ref_user["referrals"]:
                ref_user["referrals"].append(user_id)
            self.save_data()
            return True
        return False

    def get_referral_stats(self, user_id: int) -> Dict:
        user = self.get_user(user_id)
        referrals = user.get("referrals", [])
        active = sum(1 for ref in referrals if self.get_user(ref).get("games_played", 0) > 0)
        return {"total": len(referrals), "active": active, "referrer": user.get("referrer")}

    def create_promocode(self, code: str, max_activations: int, amount: int) -> bool:
        if code in self.data["promocodes"]:
            return False
        self.data["promocodes"][code] = {
            "max_activations": max_activations, "used_count": 0,
            "amount": amount, "users": []
        }
        self.save_data()
        return True

    def activate_promocode(self, user_id: int, code: str) -> Dict:
        promo = self.data["promocodes"].get(code)
        if not promo:
            return {"success": False, "reason": "not_found"}
        uid = str(user_id)
        if uid in promo["users"]:
            return {"success": False, "reason": "already_used"}
        if promo["used_count"] >= promo["max_activations"]:
            return {"success": False, "reason": "expired"}
        promo["used_count"] += 1
        promo["users"].append(uid)
        self.update_balance(user_id, promo["amount"])
        self.save_data()
        return {"success": True, "amount": promo["amount"]}

    def delete_promocode(self, code: str) -> bool:
        if code in self.data["promocodes"]:
            del self.data["promocodes"][code]
            self.save_data()
            return True
        return False

    def get_all_promocodes(self) -> Dict:
        return self.data.get("promocodes", {})

    def create_cheque(self, user_id: int, amount: int, activations: int) -> Optional[str]:
        total = amount * activations
        if total > self.get_balance(user_id) or amount <= 0 or activations <= 0 or activations > 100:
            return None
        self.update_balance(user_id, -total)
        code = secrets.token_urlsafe(8)
        while code in self.data["cheques"]:
            code = secrets.token_urlsafe(8)
        self.data["cheques"][code] = {
            "creator": str(user_id), "amount": amount,
            "max_activations": activations, "used_count": 0,
            "users": [], "created_at": datetime.now().timestamp()
        }
        self.save_data()
        return code

    def activate_cheque(self, user_id: int, code: str) -> Dict:
        cheque = self.data["cheques"].get(code)
        if not cheque:
            return {"success": False, "reason": "not_found"}
        uid = str(user_id)
        if uid in cheque["users"]:
            return {"success": False, "reason": "already_used"}
        if cheque["used_count"] >= cheque["max_activations"]:
            return {"success": False, "reason": "expired"}
        cheque["used_count"] += 1
        cheque["users"].append(uid)
        self.data["used_cheques"].append({
            "code": code, "user": uid, "amount": cheque["amount"], "time": datetime.now().timestamp()
        })
        self.update_balance(user_id, cheque["amount"])
        self.save_data()
        return {"success": True, "amount": cheque["amount"]}

    def get_my_cheques(self, user_id: int) -> List:
        return [{"code": c, "amount": d["amount"], "max": d["max_activations"],
                 "used": d["used_count"]} for c, d in self.data["cheques"].items() if d["creator"] == str(user_id)]

    def get_cheque_stats(self, user_id: int) -> Dict:
        used = [i for i in self.data.get("used_cheques", []) if i["user"] == str(user_id)]
        return {"total_used": len(used), "total_amount": sum(u["amount"] for u in used)}

    def claim_daily(self, user_id: int) -> Dict:
        user = self.get_user(user_id)
        now = datetime.now().timestamp()
        last = user.get("last_daily", 0)
        if now - last < 86400:
            return {"success": False, "remaining": 86400 - (now - last)}
        streak = user.get("daily_streak", 0)
        if now - last > 172800:
            streak = 0
        streak += 1
        reward = 5000 + (streak * 500)
        if streak >= 7:
            reward += 10000
            streak = 0
        self.update_balance(user_id, reward)
        user["last_daily"] = now
        user["daily_streak"] = streak
        self.save_data()
        return {"success": True, "reward": reward, "streak": streak}

    def add_to_watchlist(self, watcher_id: int, target_id: int) -> bool:
        watcher = str(watcher_id)
        target = str(target_id)
        if watcher not in self.data["watchlist"]:
            self.data["watchlist"][watcher] = []
        if target in self.data["watchlist"][watcher]:
            return False
        self.data["watchlist"][watcher].append(target)
        self.save_data()
        return True

# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========
def parse_amount(amount_str: str, current_balance: int = None) -> int:
    if not amount_str:
        return 0
    amount_str = str(amount_str).lower().strip().replace(',', '.')
    if amount_str == 'all' and current_balance is not None:
        return current_balance
    suffixes = [('кк', 10**6), ('мм', 10**12), ('бб', 10**18), ('тт', 10**24),
                ('к', 1000), ('м', 10**6), ('б', 10**9), ('т', 10**12),
                ('qa', 10**15), ('qi', 10**18), ('sx', 10**21), ('sp', 10**24)]
    for suffix, mult in suffixes:
        if amount_str.endswith(suffix):
            try:
                return int(float(amount_str[:-len(suffix)]) * mult)
            except:
                continue
    try:
        return int(float(amount_str))
    except:
        return 0

def format_number(num: int) -> str:
    if num >= 10**33: return f"{num/10**33:.1f}D".rstrip('0').rstrip('.')
    if num >= 10**30: return f"{num/10**30:.1f}N".rstrip('0').rstrip('.')
    if num >= 10**27: return f"{num/10**27:.1f}O".rstrip('0').rstrip('.')
    if num >= 10**24: return f"{num/10**24:.1f}Sp".rstrip('0').rstrip('.')
    if num >= 10**21: return f"{num/10**21:.1f}Sx".rstrip('0').rstrip('.')
    if num >= 10**18: return f"{num/10**18:.1f}Qi".rstrip('0').rstrip('.')
    if num >= 10**15: return f"{num/10**15:.1f}Qa".rstrip('0').rstrip('.')
    if num >= 10**12: return f"{num/10**12:.1f}T".rstrip('0').rstrip('.')
    if num >= 10**9: return f"{num/10**9:.1f}B".rstrip('0').rstrip('.')
    if num >= 10**6: return f"{num/10**6:.1f}M".rstrip('0').rstrip('.')
    if num >= 1000: return f"{num/1000:.1f}K".rstrip('0').rstrip('.')
    return f"{num:,}".replace(",", " ")

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
db = Database()
BONUS_COOLDOWN = 3600

# Активные игры
active_crash_games = {}
active_dice_games = {}
active_mines_games = {}
active_russian_roulette_games = {}
active_guess_games = {}
active_euro_roulette_games = {}
active_poker_games = {}
admin_sessions = {}

# Множители для мин (макс 30x)
MINES_MULTIPLIERS = {
    1: {1: 1.02, 2: 1.04, 3: 1.06, 4: 1.08, 5: 1.11, 6: 1.14, 7: 1.17, 8: 1.21, 9: 1.25, 10: 1.30,
        11: 1.35, 12: 1.41, 13: 1.47, 14: 1.54, 15: 1.62, 16: 1.71, 17: 1.81, 18: 1.92, 19: 2.04, 20: 2.18,
        21: 2.33, 22: 2.50, 23: 2.69, 24: 2.90},
    2: {1: 1.04, 2: 1.09, 3: 1.14, 4: 1.20, 5: 1.27, 6: 1.35, 7: 1.44, 8: 1.54, 9: 1.65, 10: 1.78,
        11: 1.92, 12: 2.08, 13: 2.27, 14: 2.50, 15: 2.78, 16: 3.13, 17: 3.57, 18: 4.17, 19: 5.00, 20: 6.25,
        21: 7.69, 22: 10.00, 23: 12.50, 24: 15.00, 25: 20.00, 26: 25.00, 27: 30.00},
    3: {1: 1.06, 2: 1.14, 3: 1.23, 4: 1.33, 5: 1.45, 6: 1.58, 7: 1.74, 8: 1.92, 9: 2.14, 10: 2.40,
        11: 2.73, 12: 3.16, 13: 3.70, 14: 4.40, 15: 5.30, 16: 6.50, 17: 8.20, 18: 10.70, 19: 14.30, 20: 20.00,
        21: 25.00, 22: 30.00},
    4: {1: 1.09, 2: 1.20, 3: 1.33, 4: 1.50, 5: 1.71, 6: 2.00, 7: 2.40, 8: 3.00, 9: 3.75, 10: 5.00,
        11: 6.50, 12: 8.50, 13: 12.00, 14: 16.00, 15: 22.00, 16: 30.00},
    5: {1: 1.12, 2: 1.27, 3: 1.45, 4: 1.69, 5: 2.00, 6: 2.40, 7: 3.00, 8: 3.80, 9: 5.00, 10: 7.00,
        11: 10.00, 12: 14.00, 13: 20.00, 14: 25.00, 15: 30.00}
}

GAMES_50 = {
    'монетка': {'emoji': '🪙', 'name': 'МОНЕТКА', 'desc': 'Орёл или Решка?', 'mult': 2.0,
                'options': {'орёл': 'heads', 'решка': 'tails'}},
    'дуэль': {'emoji': '⚔️', 'name': 'ДУЭЛЬ', 'desc': 'Ты или противник?', 'mult': 2.0,
              'options': {'я': 'me', 'противник': 'enemy'}},
    'гонки': {'emoji': '🏎️', 'name': 'ГОНКИ', 'desc': 'Красный или Синий?', 'mult': 2.0,
              'options': {'красный': 'red', 'синий': 'blue'}},
    'карта': {'emoji': '🃏', 'name': 'КАРТА', 'desc': 'Чёрная или Красная?', 'mult': 2.0,
              'options': {'чёрная': 'black', 'красная': 'red'}},
    'кристалл': {'emoji': '💎', 'name': 'КРИСТАЛЛ', 'desc': 'Свет или Тьма?', 'mult': 2.0,
                 'options': {'свет': 'light', 'тьма': 'dark'}}
}

EMOJI = {
    "dart": "🎯", "coin": "💎", "bonus": "🎁", "win": "✅", "lose": "❌",
    "party": "🎉", "admin": "👑", "ban": "🔨", "unban": "🔓", "dice": "🎲",
    "join": "🤝", "cancel": "❌", "crash": "💥", "gem": "💎", "sword": "⚔️",
    "crown": "👑", "coinflip": "🪙", "race": "🏎️", "card": "🃏", "stats": "📊",
    "top": "🏆", "support": "🆘", "info": "ℹ️", "warning": "⚠️", "fire": "🔥",
    "star": "⭐", "shield": "🛡️", "target": "🎯", "magic": "✨", "referral": "🔗",
    "gift": "🎁", "cheque": "🧾", "promo": "🎫", "share": "📤", "copy": "📋",
    "clock": "⏰", "football": "⚽", "bomb": "💣", "mine": "💎", "skull": "💀",
    "gun": "🔫", "bullet": "💥", "rocket": "🚀", "slot": "🎰", "wheel": "🎡",
    "clan": "🏰", "achievement": "🏅", "daily": "📅", "history": "📜", "watch": "👁️",
    "shop": "🛒", "level": "📈", "quest": "📋", "war": "⚔️"
}

def get_multiplier_emoji(mult: float) -> str:
    if mult >= 10: return "🔥"
    elif mult >= 5: return "⭐"
    elif mult >= 2: return "✨"
    return "💰"

def get_crash_probability(target_mult: float) -> float:
    if target_mult <= 1: return 1.0
    return max(0.0001, min(0.95, 1.0 / (target_mult ** 1.5)))

# ---------- КЛАВИАТУРЫ ----------
def get_main_keyboard(user_id: int = None) -> InlineKeyboardMarkup:
    keyboard = [
        [InlineKeyboardButton("💎 БАЛАНС", callback_data='balance'),
         InlineKeyboardButton("🎁 БОНУС", callback_data='bonus'),
         InlineKeyboardButton("📅 ДЕЙЛИ", callback_data='daily')],
        [InlineKeyboardButton("🎯 ДАРТС", callback_data='darts_info'),
         InlineKeyboardButton("🎲 КОСТИ", callback_data='dice_info'),
         InlineKeyboardButton("💎 МИНЫ", callback_data='mines_info')],
        [InlineKeyboardButton("⚽ ФУТБОЛ", callback_data='football_info'),
         InlineKeyboardButton("🔫 РУЛЕТКА", callback_data='roulette_info'),
         InlineKeyboardButton("🚀 КРАШ", callback_data='crash_info')],
        [InlineKeyboardButton("🪙 50/50", callback_data='games50_info'),
         InlineKeyboardButton("🏆 ТОП", callback_data='top15'),
         InlineKeyboardButton("📊 ПРОФИЛЬ", callback_data='profile')],
        [InlineKeyboardButton("🏅 ДОСТИЖЕНИЯ", callback_data='achievements'),
         InlineKeyboardButton("🏰 КЛАН", callback_data='clan_menu'),
         InlineKeyboardButton("🧾 ЧЕКИ", callback_data='cheques_menu')],
        [InlineKeyboardButton("🎫 ПРОМОКОД", callback_data='activate_promo_menu'),
         InlineKeyboardButton("📜 ИСТОРИЯ", callback_data='history_menu'),
         InlineKeyboardButton("👁️ ВОЧЛИСТ", callback_data='watchlist_menu')],
        [InlineKeyboardButton("🛒 МАГАЗИН", callback_data='shop_menu'),
         InlineKeyboardButton("📈 УРОВЕНЬ", callback_data='level_info'),
         InlineKeyboardButton("📋 ЗАДАНИЯ", callback_data='quests_menu')],
        [InlineKeyboardButton("🆘 ПОДДЕРЖКА", url=f'https://t.me/{SUPPORT_USERNAME.replace("@", "")}'),
         InlineKeyboardButton("ℹ️ ПОМОЩЬ", callback_data='help_info')],
        [InlineKeyboardButton("📢 КАНАЛ", url=f'https://t.me/{CHANNEL_USERNAME.replace("@", "")}')],
    ]
    if user_id and admin_sessions.get(str(user_id)):
        keyboard.append([InlineKeyboardButton("👑 АДМИН ПАНЕЛЬ", callback_data='admin_panel')])
    return InlineKeyboardMarkup(keyboard)

def get_shop_keyboard() -> InlineKeyboardMarkup:
    items = db.get_shop_items()
    keyboard = []
    for item_id, item in items.items():
        keyboard.append([InlineKeyboardButton(f"{item['name']} - {format_number(item['price'])} MS", callback_data=f"buy_{item_id}")])
    keyboard.append([InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')])
    return InlineKeyboardMarkup(keyboard)

def get_quests_keyboard(user_id: int) -> InlineKeyboardMarkup:
    quests = db.get_daily_quests(user_id)
    keyboard = []
    for q in quests:
        status = f"{q['progress']}/{q['target']}"
        keyboard.append([InlineKeyboardButton(f"{q['name']} ({status})", callback_data=f"quest_{q['id']}")])
    keyboard.append([InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')])
    return InlineKeyboardMarkup(keyboard)

def get_clan_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏰 СОЗДАТЬ КЛАН", callback_data='clan_create')],
        [InlineKeyboardButton("🔍 ИНФО КЛАНА", callback_data='clan_info')],
        [InlineKeyboardButton("🤝 ВСТУПИТЬ В КЛАН", callback_data='clan_join_menu')],
        [InlineKeyboardButton("🚪 ВЫЙТИ ИЗ КЛАНА", callback_data='clan_leave')],
        [InlineKeyboardButton("⚔️ КЛАНОВАЯ ВОЙНА", callback_data='clan_war_menu')],
        [InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')]
    ])

def get_cheques_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🧾 СОЗДАТЬ ЧЕК", callback_data='create_cheque')],
        [InlineKeyboardButton("🎁 АКТИВИРОВАТЬ ЧЕК", callback_data='activate_cheque')],
        [InlineKeyboardButton("📊 МОИ ЧЕКИ", callback_data='my_cheques')],
        [InlineKeyboardButton("📊 СТАТИСТИКА ЧЕКОВ", callback_data='cheque_stats')],
        [InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')]
    ])

def get_admin_panel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💎 ВЫДАТЬ MS", callback_data='admin_give')],
        [InlineKeyboardButton("💎 ЗАБРАТЬ MS", callback_data='admin_take')],
        [InlineKeyboardButton("🎫 СОЗДАТЬ ПРОМОКОД", callback_data='admin_create_promo')],
        [InlineKeyboardButton("📋 СПИСОК ПРОМОКОДОВ", callback_data='admin_list_promos')],
        [InlineKeyboardButton("🔨 ЗАБАНИТЬ", callback_data='admin_ban')],
        [InlineKeyboardButton("🔓 РАЗБАНИТЬ", callback_data='admin_unban')],
        [InlineKeyboardButton("📊 СТАТИСТИКА", callback_data='admin_stats')],
        [InlineKeyboardButton("🚫 СПИСОК БАНОВ", callback_data='admin_bans')],
        [InlineKeyboardButton("📢 РАССЫЛКА", callback_data='admin_broadcast')],
        [InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')],
        [InlineKeyboardButton("👋 ВЫЙТИ", callback_data='admin_logout')]
    ])

def get_dice_keyboard(game_id: str, current_players: int, max_players: int, creator_id: str, user_id: int) -> InlineKeyboardMarkup:
    if creator_id == str(user_id) and current_players >= 2:
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🎲 НАЧАТЬ ИГРУ", callback_data=f'dice_start_{game_id}')],
            [InlineKeyboardButton("❌ ОТМЕНИТЬ ИГРУ", callback_data=f'dice_cancel_game_{game_id}')],
            [InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')]
        ])
    else:
        return InlineKeyboardMarkup([
            [InlineKeyboardButton(f"🤝 УЧАСТВОВАТЬ ({current_players}/{max_players})", callback_data=f'dice_join_{game_id}')],
            [InlineKeyboardButton("❌ ОТМЕНИТЬ СТАВКУ", callback_data=f'dice_cancel_{game_id}')],
            [InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')]
        ])

def get_crash_keyboard(game_id: str, bet: int, target_mult: float) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 ЗАПУСТИТЬ", callback_data=f'crash_launch_{game_id}')],
        [InlineKeyboardButton(f"💰 ЗАБРАТЬ {format_number(int(bet * target_mult))} (x{target_mult:.2f})", callback_data=f'crash_cashout_{game_id}')],
        [InlineKeyboardButton("❌ ЗАБРАТЬ СТАВКУ", callback_data=f'crash_cancel_{game_id}')],
        [InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')]
    ])

def get_mines_keyboard(game_id: str, mines_count: int, revealed: List[int], current_mult: float, bet: int, user_id: int) -> InlineKeyboardMarkup:
    keyboard = []
    for i in range(0, 25, 5):
        row = []
        for j in range(5):
            cell = i + j
            if cell in revealed:
                row.append(InlineKeyboardButton("💎", callback_data=f'mines_noop_{game_id}'))
            else:
                row.append(InlineKeyboardButton("⬛", callback_data=f'mines_reveal_{game_id}_{cell}'))
        keyboard.append(row)
    win_amount = int(bet * current_mult)
    keyboard.append([InlineKeyboardButton(f"💰 ЗАБРАТЬ {format_number(win_amount)} (x{current_mult:.2f})", callback_data=f'mines_cashout_{game_id}')])
    keyboard.append([InlineKeyboardButton("❌ ВЫЙТИ", callback_data=f'mines_exit_{game_id}')])
    return InlineKeyboardMarkup(keyboard)

def get_roulette_keyboard(game_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔫 ВЫСТРЕЛИТЬ", callback_data=f'roulette_shoot_{game_id}')],
        [InlineKeyboardButton("❌ ЗАБРАТЬ СТАВКУ", callback_data=f'roulette_cancel_{game_id}')],
        [InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')]
    ])

def get_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("❌ НАЗАД", callback_data='back_to_main')]])

# ---------- ИГРЫ (v4.3) ----------
async def darts_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 3:
        await update.message.reply_text("🎯 *ДАРТС*\n\nФормат: `дартс [сумма] [красное/белое/центр]`", parse_mode='Markdown')
        return
    amount_str = parts[1]
    bet_color = parts[2].lower()
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    color_map = {'красное': 'red', 'белое': 'white', 'центр': 'center'}
    if bet_color not in color_map:
        await update.message.reply_text("❌ Доступно: красное, белое, центр", parse_mode='Markdown')
        return
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    msg = await update.message.reply_text(f"{EMOJI['dart']} *БРОСОК...*", parse_mode='Markdown')
    await asyncio.sleep(0.8)
    result = random.choices(['red', 'white', 'center'], weights=[0.4, 0.4, 0.2])[0]
    multiplier = 3.1 if result == 'center' else 2.05
    for _ in range(3):
        await msg.edit_text(f"{EMOJI['dart']}➡️ *БРОСОК...*", parse_mode='Markdown')
        await asyncio.sleep(0.2)
        await msg.edit_text(f"➡️{EMOJI['dart']} *БРОСОК...*", parse_mode='Markdown')
        await asyncio.sleep(0.2)
    if color_map[bet_color] == result:
        win = int(bet * multiplier)
        db.update_balance(user.id, win)
        db.update_stats(user.id, bet, win, True, "darts")
        db.add_transaction(user.id, "Выигрыш", win, f"Дартс x{multiplier}")
        await update.message.reply_text(f"{EMOJI['win']} *ПОБЕДА!* {get_multiplier_emoji(multiplier)}\n\n🎯 Множитель: *x{multiplier}*\n💎 +{format_number(win)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    else:
        db.update_stats(user.id, bet, 0, False, "darts")
        await update.message.reply_text(f"{EMOJI['lose']} *ПРОИГРЫШ!*\n💎 -{format_number(bet)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def dice_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 3:
        await update.message.reply_text("🎲 *КУБИК*\n\nФормат: `кубик [сумма] [больше/меньше]`", parse_mode='Markdown')
        return
    amount_str = parts[1]
    choice = parts[2].lower()
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if choice not in ['больше', 'меньше']:
        await update.message.reply_text("❌ Выберите: больше или меньше", parse_mode='Markdown')
        return
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    msg = await update.message.reply_dice(emoji="🎲")
    await asyncio.sleep(2)
    roll = msg.dice.value
    if (choice == 'больше' and roll > 3) or (choice == 'меньше' and roll < 3):
        win = int(bet * 2.1)
        db.update_balance(user.id, win)
        db.update_stats(user.id, bet, win, True, "dice")
        await update.message.reply_text(f"{EMOJI['win']} *ПОБЕДА!* {EMOJI['fire']}\n\n🎲 *Выпало:* {roll}\n💎 +{format_number(win)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    elif roll == 3:
        db.update_balance(user.id, bet)
        await update.message.reply_text(f"⚖️ *НИЧЬЯ!* 🎲 {roll}\n💎 Ставка возвращена", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    else:
        db.update_stats(user.id, bet, 0, False, "dice")
        await update.message.reply_text(f"{EMOJI['lose']} *ПРОИГРЫШ!* 🎲 {roll}\n💎 -{format_number(bet)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def dice_game_fast(update: Update, context: ContextTypes.DEFAULT_TYPE, bet: int, choice: str):
    user = update.effective_user
    db.update_balance(user.id, -bet)
    roll = random.randint(1, 6)
    if (choice == 'больше' and roll > 3) or (choice == 'меньше' and roll < 3):
        win = int(bet * 2.1)
        db.update_balance(user.id, win)
        db.update_stats(user.id, bet, win, True, "dice")
        await update.message.reply_text(f"⚡ *БЫСТРАЯ ИГРА!* ✅ ПОБЕДА! 🎲 {roll}\n💎 +{format_number(win)} MS", parse_mode='Markdown')
    elif roll == 3:
        db.update_balance(user.id, bet)
        await update.message.reply_text(f"⚡ *БЫСТРАЯ ИГРА!* ⚖️ НИЧЬЯ! 🎲 {roll}", parse_mode='Markdown')
    else:
        db.update_stats(user.id, bet, 0, False, "dice")
        await update.message.reply_text(f"⚡ *БЫСТРАЯ ИГРА!* ❌ ПРОИГРЫШ! 🎲 {roll}\n💎 -{format_number(bet)} MS", parse_mode='Markdown')

async def football_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 3:
        await update.message.reply_text("⚽ *ФУТБОЛ*\n\nФормат: `футбол [сумма] [гол/мимо]`", parse_mode='Markdown')
        return
    amount_str = parts[1]
    choice = parts[2].lower()
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if choice not in ['гол', 'мимо']:
        await update.message.reply_text("❌ Выберите: гол или мимо", parse_mode='Markdown')
        return
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    msg = await update.message.reply_dice(emoji="⚽")
    await asyncio.sleep(2)
    result = "гол" if msg.dice.value >= 4 else "мимо"
    if choice == result:
        win = int(bet * 2.1)
        db.update_balance(user.id, win)
        db.update_stats(user.id, bet, win, True, "football")
        await update.message.reply_text(f"{EMOJI['win']} *ГОООЛ!* {EMOJI['football']}\n💎 +{format_number(win)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    else:
        db.update_stats(user.id, bet, 0, False, "football")
        await update.message.reply_text(f"{EMOJI['lose']} *МИМО!* {EMOJI['football']}\n💎 -{format_number(bet)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def football_game_fast(update: Update, context: ContextTypes.DEFAULT_TYPE, bet: int, choice: str):
    user = update.effective_user
    db.update_balance(user.id, -bet)
    result = "гол" if random.randint(1, 6) >= 4 else "мимо"
    if choice == result:
        win = int(bet * 2.1)
        db.update_balance(user.id, win)
        db.update_stats(user.id, bet, win, True, "football")
        await update.message.reply_text(f"⚡ *БЫСТРАЯ ИГРА!* ✅ {result.upper()}! +{format_number(win)} MS", parse_mode='Markdown')
    else:
        db.update_stats(user.id, bet, 0, False, "football")
        await update.message.reply_text(f"⚡ *БЫСТРАЯ ИГРА!* ❌ {result.upper()}! -{format_number(bet)} MS", parse_mode='Markdown')

async def game50_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, game_type: str):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    game = GAMES_50.get(game_type)
    if not game:
        return
    parts = update.message.text.split()
    if len(parts) < 3:
        options = list(game['options'].keys())
        await update.message.reply_text(
            f"{game['emoji']} *{game['name']}* {game['emoji']}\n\n"
            f"📝 *Формат:* `{game_type} [сумма] [{'/'.join(options)}]`\n"
            f"💰 *Выигрыш:* x{game['mult']}",
            parse_mode='Markdown'
        )
        return
    amount_str = parts[1]
    choice = parts[2].lower()
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if choice not in game['options']:
        await update.message.reply_text(f"❌ Доступно: {', '.join(game['options'].keys())}", parse_mode='Markdown')
        return
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    msg = await update.message.reply_text(f"{game['emoji']} {game['desc']} 🔄", parse_mode='Markdown')
    await asyncio.sleep(1.5)
    result = random.choice(list(game['options'].values()))
    result_ru = next(ru for ru, en in game['options'].items() if en == result)
    if game['options'][choice] == result:
        win = int(bet * game['mult'])
        db.update_balance(user.id, win)
        db.update_stats(user.id, bet, win, True, game_type)
        await msg.edit_text(f"{EMOJI['win']} *ПОБЕДА В {game['name']}!* {EMOJI['party']}\n\n🎲 *Ваш выбор:* {choice.upper()}\n🎲 *Результат:* {result_ru.upper()}\n💎 +{format_number(win)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    else:
        db.update_stats(user.id, bet, 0, False, game_type)
        await msg.edit_text(f"{EMOJI['lose']} *ПРОИГРЫШ В {game['name']}!*\n\n🎲 *Ваш выбор:* {choice.upper()}\n🎲 *Результат:* {result_ru.upper()}\n💎 -{format_number(bet)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def game50_fast(update: Update, context: ContextTypes.DEFAULT_TYPE, game_type: str, bet: int, choice: str):
    user = update.effective_user
    game = GAMES_50.get(game_type)
    if not game:
        return
    db.update_balance(user.id, -bet)
    result = random.choice(list(game['options'].values()))
    result_ru = next(ru for ru, en in game['options'].items() if en == result)
    if game['options'][choice] == result:
        win = int(bet * game['mult'])
        db.update_balance(user.id, win)
        db.update_stats(user.id, bet, win, True, game_type)
        await update.message.reply_text(f"⚡ *БЫСТРАЯ ИГРА!* ✅ ПОБЕДА! {choice.upper()} → {result_ru.upper()}\n💎 +{format_number(win)} MS", parse_mode='Markdown')
    else:
        db.update_stats(user.id, bet, 0, False, game_type)
        await update.message.reply_text(f"⚡ *БЫСТРАЯ ИГРА!* ❌ ПРОИГРЫШ! {choice.upper()} → {result_ru.upper()}\n💎 -{format_number(bet)} MS", parse_mode='Markdown')

async def create_dice_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 3:
        await update.message.reply_text(
            "🎲 *КОСТИ (МУЛЬТИПЛЕЕР)* 🎲\n\n"
            "📝 *Формат:* `кости [сумма] [игроки 2-8]`\n"
            "💡 *Пример:* `кости 1000 4`\n\n"
            "💰 *Победитель забирает 95% банка!*",
            parse_mode='Markdown'
        )
        return
    amount_str = parts[1]
    max_players = int(parts[2])
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    if max_players < 2 or max_players > 8:
        await update.message.reply_text("❌ Игроков: от 2 до 8!", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    game_id = str(datetime.now().timestamp())
    active_dice_games[game_id] = {
        'creator_id': str(user.id), 'creator_name': user.first_name,
        'bet_amount': bet, 'max_players': max_players,
        'players': [{'id': str(user.id), 'name': user.first_name, 'bet': bet}],
        'status': 'waiting', 'created_at': datetime.now()
    }
    await show_dice_game(update, context, game_id, is_new=True)

async def show_dice_game(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str, is_new: bool = False, callback_query=None):
    game = active_dice_games.get(game_id)
    if not game:
        return
    current = len(game['players'])
    max_p = game['max_players']
    total_pool = game['bet_amount'] * current
    winner_takes = int(total_pool * 0.95)
    players_list = "\n".join([f"{i+1}. {p['name']} — 💎 {format_number(p['bet'])} MS" for i, p in enumerate(game['players'])])
    text = (
        f"{EMOJI['dice']} *ИГРА В КОСТИ* {EMOJI['dice']}\n\n"
        f"💰 Ставка: {format_number(game['bet_amount'])} MS\n"
        f"👥 Игроки: {current}/{max_p}\n"
        f"🏆 Банк: {format_number(total_pool)} MS\n"
        f"🎯 Выигрыш: {format_number(winner_takes)} MS (95%)\n\n"
        f"👤 *Участники:*\n{players_list}\n\n"
        f"⏳ *Ожидание игроков...*"
    )
    user = update.effective_user if not callback_query else callback_query.from_user
    keyboard = get_dice_keyboard(game_id, current, max_p, game['creator_id'], user.id)
    if is_new and update.message:
        await update.message.reply_text(text, parse_mode='Markdown', reply_markup=keyboard)
    elif callback_query:
        await callback_query.edit_message_text(text, parse_mode='Markdown', reply_markup=keyboard)

async def dice_join(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_dice_games.get(game_id)
    if not game or game['status'] != 'waiting':
        await query.answer("❌ Игра недоступна!", show_alert=True)
        return
    for p in game['players']:
        if p['id'] == str(user.id):
            await query.answer("❌ Вы уже участвуете!", show_alert=True)
            return
    if len(game['players']) >= game['max_players']:
        await query.answer("❌ Игра заполнена!", show_alert=True)
        return
    balance = db.get_balance(user.id)
    if balance < game['bet_amount']:
        await query.answer(f"❌ Нужно {format_number(game['bet_amount'])} MS!", show_alert=True)
        return
    db.update_balance(user.id, -game['bet_amount'])
    game['players'].append({'id': str(user.id), 'name': user.first_name, 'bet': game['bet_amount']})
    await query.answer("✅ Вы присоединились!")
    await show_dice_game(update, context, game_id, callback_query=query)

async def dice_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_dice_games.get(game_id)
    if not game or game['status'] != 'waiting':
        await query.answer("❌ Отменить нельзя!", show_alert=True)
        return
    for i, p in enumerate(game['players']):
        if p['id'] == str(user.id):
            db.update_balance(user.id, p['bet'])
            game['players'].pop(i)
            await query.answer("✅ Вы вышли! Ставка возвращена.")
            if len(game['players']) == 0:
                del active_dice_games[game_id]
                await query.edit_message_text("❌ *Игра отменена*", parse_mode='Markdown')
            else:
                if game['creator_id'] == str(user.id) and game['players']:
                    game['creator_id'] = game['players'][0]['id']
                    game['creator_name'] = game['players'][0]['name']
                await show_dice_game(update, context, game_id, callback_query=query)
            return
    await query.answer("❌ Вы не участвуете!", show_alert=True)

async def dice_cancel_game(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_dice_games.get(game_id)
    if not game or game['creator_id'] != str(user.id):
        await query.answer("❌ Нельзя!", show_alert=True)
        return
    for p in game['players']:
        db.update_balance(int(p['id']), p['bet'])
    del active_dice_games[game_id]
    await query.edit_message_text("❌ *Игра отменена. Ставки возвращены.*", parse_mode='Markdown')

async def dice_start(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_dice_games.get(game_id)
    if not game or game['creator_id'] != str(user.id) or len(game['players']) < 2:
        await query.answer("❌ Нельзя начать!", show_alert=True)
        return
    game['status'] = 'playing'
    await query.edit_message_text("🎲 *ИГРА НАЧАЛАСЬ!*\n\nБросаем кости...", parse_mode='Markdown')
    await asyncio.sleep(1)
    results = []
    for p in game['players']:
        roll = random.randint(1, 6)
        results.append({'player': p, 'roll': roll})
    results.sort(key=lambda x: x['roll'], reverse=True)
    winner = results[0]
    ties = [r for r in results if r['roll'] == winner['roll']]
    if len(ties) > 1:
        new_results = []
        for t in ties:
            new_results.append({'player': t['player'], 'roll': random.randint(1, 6)})
        new_results.sort(key=lambda x: x['roll'], reverse=True)
        winner = new_results[0]
    total_pool = game['bet_amount'] * len(game['players'])
    win_amount = int(total_pool * 0.95)
    db.update_balance(int(winner['player']['id']), win_amount)
    db.update_stats(int(winner['player']['id']), game['bet_amount'], win_amount, True, "dice_multi")
    db.add_transaction(int(winner['player']['id']), "Выигрыш", win_amount, "Кости (мультиплеер)")
    results_text = f"{EMOJI['dice']} *РЕЗУЛЬТАТЫ:*\n\n"
    for r in results:
        medal = "🏆" if r['player']['id'] == winner['player']['id'] else "📌"
        results_text += f"{medal} {r['player']['name']}: *{r['roll']}*\n"
    results_text += f"\n{EMOJI['party']} *ПОБЕДИТЕЛЬ:* {winner['player']['name']}\n"
    results_text += f"💎 *Выигрыш:* {format_number(win_amount)} MS"
    del active_dice_games[game_id]
    await query.edit_message_text(results_text, parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def mines_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 3:
        await update.message.reply_text("💎 *МИНЫ (МАКС x30)* 💎\n\nФормат: `мины [сумма] [бомбы 1-5]`\nПример: `мины 1000 3`", parse_mode='Markdown')
        return
    amount_str = parts[1]
    mines_count = int(parts[2])
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if mines_count < 1 or mines_count > 5:
        await update.message.reply_text("❌ Бомб: от 1 до 5!", parse_mode='Markdown')
        return
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    db.update_stats(user.id, bet, 0, False, "mines")
    game_id = str(datetime.now().timestamp())
    bomb_positions = random.sample(range(25), mines_count)
    active_mines_games[game_id] = {
        'user_id': str(user.id), 'bet_amount': bet, 'mines_count': mines_count,
        'bomb_positions': bomb_positions, 'revealed': [], 'current_mult': 1.0,
        'cells_opened': 0, 'status': 'active'
    }
    await update.message.reply_text(
        f"{EMOJI['mine']} *ИГРА МИНЫ* {EMOJI['mine']}\n\n"
        f"💰 Ставка: {format_number(bet)} MS\n"
        f"💣 Бомб: {mines_count}\n"
        f"📈 Множитель: x1.00\n\n"
        f"*Открывай алмазы 💎!*",
        parse_mode='Markdown',
        reply_markup=get_mines_keyboard(game_id, mines_count, [], 1.0, bet, user.id)
    )

async def mines_reveal(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str, cell: int):
    query = update.callback_query
    user = query.from_user
    game = active_mines_games.get(game_id)
    if not game or game['user_id'] != str(user.id):
        await query.answer("❌ Игра не найдена!", show_alert=True)
        return
    if game['status'] != 'active':
        await query.answer("❌ Игра завершена!", show_alert=True)
        return
    if cell in game['bomb_positions']:
        del active_mines_games[game_id]
        await query.edit_message_text(f"{EMOJI['crash']} *ВЗРЫВ БОМБЫ!*\n\n💎 Ставка потеряна: {format_number(game['bet_amount'])} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
        return
    game['revealed'].append(cell)
    game['cells_opened'] += 1
    mines = game['mines_count']
    opened = game['cells_opened']
    if mines in MINES_MULTIPLIERS and opened in MINES_MULTIPLIERS[mines]:
        game['current_mult'] = MINES_MULTIPLIERS[mines][opened]
    else:
        safe = 25 - mines
        prob = 1.0
        for i in range(opened):
            prob *= (safe - i) / (25 - i)
        game['current_mult'] = min(30.0, 1.0 / prob if prob > 0 else 30.0)
    current_win = int(game['bet_amount'] * game['current_mult'])
    if opened == (25 - mines):
        win = current_win
        db.update_balance(user.id, win)
        db.update_stats(user.id, game['bet_amount'], win, True, "mines")
        db.add_transaction(user.id, "Выигрыш", win, f"Мины x{game['current_mult']:.2f}")
        del active_mines_games[game_id]
        await query.edit_message_text(f"{EMOJI['party']} *ПОЛНАЯ ПОБЕДА!*\n📈 Множитель: x{game['current_mult']:.2f}\n💎 +{format_number(win)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
        return
    await query.edit_message_text(
        f"{EMOJI['win']} *АЛМАЗ НАЙДЕН!*\n\n📈 Открыто: {opened}/{25 - mines}\n💰 Множитель: x{game['current_mult']:.2f}\n💎 Выигрыш: {format_number(current_win)} MS",
        parse_mode='Markdown',
        reply_markup=get_mines_keyboard(game_id, mines, game['revealed'], game['current_mult'], game['bet_amount'], user.id)
    )

async def mines_cashout(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_mines_games.get(game_id)
    if not game or game['user_id'] != str(user.id):
        await query.answer("❌ Игра не найдена!", show_alert=True)
        return
    win = int(game['bet_amount'] * game['current_mult'])
    db.update_balance(user.id, win)
    if game['cells_opened'] > 0:
        db.update_stats(user.id, game['bet_amount'], win, True, "mines")
        db.add_transaction(user.id, "Выигрыш", win, f"Мины x{game['current_mult']:.2f}")
    del active_mines_games[game_id]
    await query.edit_message_text(f"{EMOJI['win']} *ВЫ ЗАБРАЛИ ВЫИГРЫШ!*\n📈 Множитель: x{game['current_mult']:.2f}\n💎 +{format_number(win)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def mines_exit(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_mines_games.get(game_id)
    if not game or game['user_id'] != str(user.id):
        await query.answer("❌ Игра не найдена!", show_alert=True)
        return
    db.update_balance(user.id, game['bet_amount'])
    del active_mines_games[game_id]
    await query.edit_message_text(f"{EMOJI['cancel']} *ИГРА ЗАВЕРШЕНА*\n💎 Ставка возвращена: {format_number(game['bet_amount'])} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def mines_noop(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    await update.callback_query.answer("❌ Уже открыто!", show_alert=True)

async def crash_game_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 3:
        await update.message.reply_text("🚀 *КРАШ*\n\nФормат: `краш [сумма] [икс]`\nПример: `краш 1000 2`", parse_mode='Markdown')
        return
    amount_str = parts[1]
    target_mult = float(parts[2])
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if target_mult < 1.01 or target_mult > 1000:
        await update.message.reply_text("❌ Икс от 1.01 до 1000", parse_mode='Markdown')
        return
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    prob = get_crash_probability(target_mult)
    if prob < 0.0001:
        await update.message.reply_text(f"❌ Шанс слишком низкий (меньше 0.01%). Выбери икс поменьше!", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    db.update_stats(user.id, bet, 0, False, "crash")
    game_id = str(datetime.now().timestamp())
    active_crash_games[game_id] = {
        'user_id': str(user.id), 'bet_amount': bet,
        'target_mult': target_mult, 'status': 'active'
    }
    win_amount = int(bet * target_mult)
    prob_percent = prob * 100
    await update.message.reply_text(
        f"{EMOJI['rocket']} *ИГРА КРАШ* {EMOJI['rocket']}\n\n"
        f"💰 Ставка: {format_number(bet)} MS\n"
        f"🎯 Цель: x{target_mult:.2f}\n"
        f"📈 Шанс: {prob_percent:.4f}%\n"
        f"💎 Потенциальный выигрыш: {format_number(win_amount)} MS\n\n"
        f"*Нажми на ракету!*",
        parse_mode='Markdown',
        reply_markup=get_crash_keyboard(game_id, bet, target_mult)
    )

async def crash_launch(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_crash_games.get(game_id)
    if not game or game['user_id'] != str(user.id):
        await query.answer("❌ Игра не найдена!", show_alert=True)
        return
    await query.edit_message_text(f"{EMOJI['rocket']} 🚀 *ЗАПУСК РАКЕТЫ!*", parse_mode='Markdown')
    await asyncio.sleep(1)
    crash_point = min(1000, max(1.01, 1.01 + random.expovariate(1.5) * 2))
    steps = [1.1, 1.2, 1.3, 1.5, 1.8, 2.0, 2.5, 3.0, 4.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0, 50.0, 70.0, 100.0, 150.0, 200.0, 300.0, 500.0, 700.0, 900.0, 1000.0]
    last_text = ""
    for step in steps:
        if step > crash_point:
            break
        if step > game['target_mult'] + 0.1 and game['target_mult'] < crash_point:
            break
        if step <= game['target_mult']:
            text = f"{EMOJI['rocket']} 🚀 *КРАШ-ТОЧКА:* x{step:.2f}...\n*Ракета летит выше!*"
            if text != last_text:
                await query.edit_message_text(text, parse_mode='Markdown')
                last_text = text
                await asyncio.sleep(0.3)
    if game['target_mult'] <= crash_point:
        win = int(game['bet_amount'] * game['target_mult'])
        db.update_balance(user.id, win)
        db.update_stats(user.id, game['bet_amount'], win, True, "crash")
        db.add_transaction(user.id, "Выигрыш", win, f"Краш x{game['target_mult']:.2f}")
        del active_crash_games[game_id]
        await query.edit_message_text(f"{EMOJI['party']} *РАКЕТА ДОЛЕТЕЛА!*\n🎯 x{game['target_mult']:.2f}\n💥 Краш: x{crash_point:.2f}\n💎 +{format_number(win)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    else:
        del active_crash_games[game_id]
        await query.edit_message_text(f"{EMOJI['crash']} *ВЗРЫВ РАКЕТЫ!*\n🎯 x{game['target_mult']:.2f}\n💥 Краш: x{crash_point:.2f}\n💎 -{format_number(game['bet_amount'])} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def crash_cashout(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_crash_games.get(game_id)
    if not game or game['user_id'] != str(user.id):
        await query.answer("❌ Игра не найдена!", show_alert=True)
        return
    db.update_balance(user.id, game['bet_amount'])
    del active_crash_games[game_id]
    await query.edit_message_text(f"{EMOJI['cancel']} *ТЫ ЗАБРАЛ СТАВКУ*\n💎 +{format_number(game['bet_amount'])} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def crash_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    await crash_cashout(update, context, game_id)

async def russian_roulette_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 2:
        await update.message.reply_text("🔫 *РУССКАЯ РУЛЕТКА*\n\nФормат: `рулетка [сумма]`\nВыигрыш: x1.6", parse_mode='Markdown')
        return
    amount_str = parts[1]
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    db.update_stats(user.id, bet, 0, False, "roulette")
    game_id = str(datetime.now().timestamp())
    active_russian_roulette_games[game_id] = {
        'user_id': str(user.id), 'bet_amount': bet, 'status': 'active', 'shot_fired': False
    }
    await update.message.reply_text(
        f"{EMOJI['gun']} *РУССКАЯ РУЛЕТКА* {EMOJI['gun']}\n\n"
        f"💰 Ставка: {format_number(bet)} MS\n"
        f"💎 Выигрыш: {format_number(int(bet * 1.6))} MS (x1.6)\n\n"
        f"*Нажми на курок!*",
        parse_mode='Markdown',
        reply_markup=get_roulette_keyboard(game_id)
    )

async def roulette_shoot(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_russian_roulette_games.get(game_id)
    if not game or game['user_id'] != str(user.id):
        await query.answer("❌ Игра не найдена!", show_alert=True)
        return
    if game.get('shot_fired'):
        await query.answer("❌ Ты уже выстрелил!", show_alert=True)
        return
    await query.edit_message_text(f"{EMOJI['gun']} 🔫 *Кручу барабан...*", parse_mode='Markdown')
    await asyncio.sleep(0.8)
    await query.edit_message_text(f"{EMOJI['gun']} 🔫 *Прицеливаюсь...*", parse_mode='Markdown')
    await asyncio.sleep(0.8)
    await query.edit_message_text(f"{EMOJI['gun']} 💥 *ЩЕЛЧОК...*", parse_mode='Markdown')
    await asyncio.sleep(0.8)
    is_dead = random.randint(1, 6) == 1
    if is_dead:
        del active_russian_roulette_games[game_id]
        await query.edit_message_text(f"{EMOJI['crash']} *ВЫ УБИТЫ!* {EMOJI['skull']}\n\n💎 Ставка потеряна: {format_number(game['bet_amount'])} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
        return
    game['shot_fired'] = True
    game['current_mult'] = 1.6
    win_amount = int(game['bet_amount'] * 1.6)
    await query.edit_message_text(
        f"{EMOJI['win']} *ВЫ ВЫЖИЛИ!* {EMOJI['party']}\n\n"
        f"💰 Ставка: {format_number(game['bet_amount'])} MS\n"
        f"💎 Выигрыш: +{format_number(win_amount)} MS\n\n"
        f"*Нажми \"Забрать\", чтобы получить выигрыш!*",
        parse_mode='Markdown',
        reply_markup=get_roulette_keyboard(game_id)
    )

async def roulette_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str):
    query = update.callback_query
    user = query.from_user
    game = active_russian_roulette_games.get(game_id)
    if not game or game['user_id'] != str(user.id):
        await query.answer("❌ Игра не найдена!", show_alert=True)
        return
    if game.get('shot_fired'):
        win_amount = int(game['bet_amount'] * 1.6)
        db.update_balance(user.id, win_amount)
        db.update_stats(user.id, game['bet_amount'], win_amount, True, "roulette")
        db.add_transaction(user.id, "Выигрыш", win_amount, "Русская рулетка x1.6")
        del active_russian_roulette_games[game_id]
        await query.edit_message_text(f"{EMOJI['win']} *ВЫ ЗАБРАЛИ ВЫИГРЫШ!*\n💎 +{format_number(win_amount)} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    else:
        db.update_balance(user.id, game['bet_amount'])
        del active_russian_roulette_games[game_id]
        await query.edit_message_text(f"{EMOJI['cancel']} *ВЫ ЗАБРАЛИ СТАВКУ*\n💎 +{format_number(game['bet_amount'])} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

# ---------- НОВЫЕ ИГРЫ (v5.0) ----------
async def guess_number_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 2:
        await update.message.reply_text("🔢 *УГАДАЙ ЧИСЛО*\n\nФормат: `угадай [сумма]`\nВыигрыш: x2 если угадаешь число от 1 до 10", parse_mode='Markdown')
        return
    amount_str = parts[1]
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    game_id = str(datetime.now().timestamp())
    active_guess_games[game_id] = {"user_id": str(user.id), "bet": bet, "status": "active"}
    await update.message.reply_text(f"🔢 *ЗАГАДАЙ ЧИСЛО от 1 до 10*\n💰 Ставка: {format_number(bet)} MS\nОтправь число в чат!", parse_mode='Markdown')

async def guess_number_answer(update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: str, guess: int):
    user = update.effective_user
    game = active_guess_games.get(game_id)
    if not game or game["user_id"] != str(user.id):
        return
    if game["status"] != "active":
        return
    secret = random.randint(1, 10)
    if guess == secret:
        win = int(game["bet"] * 2)
        db.update_balance(user.id, win)
        db.update_stats(user.id, game["bet"], win, True, "guess_number")
        await update.message.reply_text(f"🎉 *ПОБЕДА!* Число было {secret}\n💎 +{format_number(win)} MS", parse_mode='Markdown')
    else:
        db.update_stats(user.id, game["bet"], 0, False, "guess_number")
        await update.message.reply_text(f"❌ *ПРОИГРЫШ!* Число было {secret}\n💎 -{format_number(game['bet'])} MS", parse_mode='Markdown')
    del active_guess_games[game_id]

async def euro_roulette_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 3:
        await update.message.reply_text("🎡 *ЕВРОПЕЙСКАЯ РУЛЕТКА*\nФормат: `рулетка_евро [сумма] [ставка]`\nСтавки: красное, черное, четное, нечетное, число 1-36", parse_mode='Markdown')
        return
    amount_str = parts[1]
    bet_type = parts[2].lower()
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    result_num = random.randint(0, 36)
    result_color = "красное" if result_num in [1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36] else "черное" if result_num != 0 else "зеро"
    result_parity = "четное" if result_num % 2 == 0 and result_num != 0 else "нечетное"
    win = False
    mult = 0
    if bet_type == "красное" and result_color == "красное":
        win, mult = True, 2
    elif bet_type == "черное" and result_color == "черное":
        win, mult = True, 2
    elif bet_type == "четное" and result_parity == "четное":
        win, mult = True, 2
    elif bet_type == "нечетное" and result_parity == "нечетное":
        win, mult = True, 2
    elif bet_type.isdigit() and int(bet_type) == result_num:
        win, mult = True, 36
    if win:
        win_amount = int(bet * mult)
        db.update_balance(user.id, win_amount)
        db.update_stats(user.id, bet, win_amount, True, "euro_roulette")
        await update.message.reply_text(f"🎉 *ВЫИГРЫШ!* Выпало {result_num} ({result_color}, {result_parity})\n💎 +{format_number(win_amount)} MS", parse_mode='Markdown')
    else:
        db.update_stats(user.id, bet, 0, False, "euro_roulette")
        await update.message.reply_text(f"❌ *ПРОИГРЫШ!* Выпало {result_num} ({result_color}, {result_parity})\n💎 -{format_number(bet)} MS", parse_mode='Markdown')

async def poker_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 2:
        await update.message.reply_text("🃏 *ПОКЕР (5 карт)*\nФормат: `покер [сумма]`\nВыигрыш по комбинациям (x2 - x100)", parse_mode='Markdown')
        return
    amount_str = parts[1]
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -bet)
    ranks = ['2','3','4','5','6','7','8','9','10','J','Q','K','A']
    suits = ['♥', '♦', '♣', '♠']
    deck = [f"{r}{s}" for r in ranks for s in suits]
    hand = random.sample(deck, 5)
    rank_counts = {}
    for card in hand:
        r = card[:-1]
        rank_counts[r] = rank_counts.get(r, 0) + 1
    values = sorted(rank_counts.values(), reverse=True)
    mult = 1
    if values == [4,1]: mult = 50
    elif values == [3,2]: mult = 25
    elif values == [3,1,1]: mult = 10
    elif values == [2,2,1]: mult = 5
    elif values == [2,1,1,1]: mult = 2
    else: mult = 1
    win_amount = int(bet * mult) if mult > 1 else 0
    if win_amount > 0:
        db.update_balance(user.id, win_amount)
        db.update_stats(user.id, bet, win_amount, True, "poker")
        await update.message.reply_text(f"🃏 *ПОКЕР* - Ваша рука: {', '.join(hand)}\n🎉 Комбинация x{mult}! Выигрыш: {format_number(win_amount)} MS", parse_mode='Markdown')
    else:
        db.update_stats(user.id, bet, 0, False, "poker")
        await update.message.reply_text(f"🃏 *ПОКЕР* - Ваша рука: {', '.join(hand)}\n❌ Нет комбинации! Проигрыш: {format_number(bet)} MS", parse_mode='Markdown')

async def sport_bet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    parts = update.message.text.split()
    if len(parts) < 3:
        await update.message.reply_text("⚽ *СТАВКИ НА СПОРТ*\nФормат: `спорт [сумма] [команда1/команда2/ничья]`\nДоступны матчи: MANSORY FC - WORKERMEN", parse_mode='Markdown')
        return
    amount_str = parts[1]
    choice = parts[2].lower()
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    outcomes = ['mansory', 'workermen', 'draw']
    if choice not in outcomes:
        await update.message.reply_text("❌ Ставки: mansory, workermen, draw", parse_mode='Markdown')
        return
    result = random.choices(outcomes, weights=[0.45, 0.45, 0.1])[0]
    mult = 2.1 if result != 'draw' else 3.5
    if choice == result:
        win = int(bet * mult)
        db.update_balance(user.id, win)
        db.update_stats(user.id, bet, win, True, "sport")
        await update.message.reply_text(f"⚽ *ВЫИГРЫШ!* Результат: {result.upper()}\n💎 +{format_number(win)} MS", parse_mode='Markdown')
    else:
        db.update_balance(user.id, -bet)
        db.update_stats(user.id, bet, 0, False, "sport")
        await update.message.reply_text(f"⚽ *ПРОИГРЫШ!* Результат: {result.upper()}\n💎 -{format_number(bet)} MS", parse_mode='Markdown')

# ---------- ОСНОВНЫЕ КОМАНДЫ ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы! Поддержка: " + SUPPORT_USERNAME, parse_mode='Markdown')
        return
    args = context.args
    if args:
        if args[0].startswith("ref_"):
            try:
                referrer_id = int(args[0].split("_")[1])
                if referrer_id != user.id:
                    db.add_referral(user.id, referrer_id)
            except:
                pass
        elif args[0].startswith("cheque_"):
            result = db.activate_cheque(user.id, args[0].replace("cheque_", ""))
            if result["success"]:
                await update.message.reply_text(f"🎉 Чек активирован! +{format_number(result['amount'])} MS", parse_mode='Markdown')
    user_data = db.get_user(user.id)
    user_data['username'] = user.username or ''
    user_data['first_name'] = user.first_name or 'Игрок'
    db.save_data()
    balance = db.get_balance(user.id)
    level_info = db.get_level_info(user.id)
    ref_stats = db.get_referral_stats(user.id)
    welcome_text = (
        f"🌟 *ДОБРО ПОЖАЛОВАТЬ В {BOT_NAME} v{BOT_VERSION}!* 🌟\n\n"
        f"👤 *Игрок:* {user.first_name}\n"
        f"💎 *Баланс:* {format_number(balance)} MS\n"
        f"📈 *Уровень:* {level_info['level']} (XP: {level_info['xp']}/{level_info['required']})\n\n"
        f"🔗 *Реферальная ссылка:* `https://t.me/{context.bot.username}?start=ref_{user.id}`\n"
        f"📊 *Рефералов:* {ref_stats['total']} (активных: {ref_stats['active']})\n\n"
        f"🎮 *ИГРЫ:* Дартс, Кости, Мины, Футбол, Рулетка, Краш, 50/50, Угадай число, Рулетка Евро, Покер, Спорт\n"
        f"📅 *Дейли бонус:* до 15000 MS\n"
        f"🛒 *Магазин:* купи скины и бусты опыта\n"
        f"📋 *Задания:* выполняй и получай награды\n"
        f"🏰 *Кланы:* создавай, воюй, повышай уровень\n\n"
        f"*Используй кнопки ниже!*"
    )
    await update.message.reply_text(welcome_text, parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    await update.message.reply_text(
        f"ℹ️ *ПОМОЩЬ {BOT_NAME} v{BOT_VERSION}* ℹ️\n\n"
        f"*🎮 ИГРЫ:*\n"
        f"дартс, кубик, кости (мультиплеер), мины, футбол, рулетка, краш, монетка/дуэль/гонки/карта/кристалл\n"
        f"угадай, рулетка_евро, покер, спорт\n\n"
        f"*⚡ КОМАНДЫ:*\n"
        f"/balance, /profile, /top, /bonus, /daily\n"
        f"/lastgame, /history, /referral_link\n"
        f"/createcheque, /usecheque\n"
        f"/clan_create, /clan_join, /clan_info, /clan_leave\n"
        f"/shop, /quests, /level\n"
        f"/watch @username\n\n"
        f"📢 Канал: {CHANNEL_USERNAME}\n🆘 Поддержка: {SUPPORT_USERNAME}",
        parse_mode='Markdown', reply_markup=get_main_keyboard(user.id)
    )

async def balance_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    await update.message.reply_text(f"💎 *Ваш баланс:* {format_number(db.get_balance(user.id))} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    data = db.get_user(user.id)
    level_info = db.get_level_info(user.id)
    games = data.get('games_played', 0)
    wins = data.get('games_won', 0)
    winrate = (wins / games * 100) if games > 0 else 0
    refs = db.get_referral_stats(user.id)
    clan = data.get('clan', 'Нет')
    achievements = len(data.get('achievements', []))
    cheque_stats = db.get_cheque_stats(user.id)
    await update.message.reply_text(
        f"📊 *ПРОФИЛЬ* 📊\n\n"
        f"👤 {user.first_name}\n🆔 `{user.id}`\n🏰 Клан: {clan}\n📈 Уровень: {level_info['level']} (XP: {level_info['xp']}/{level_info['required']})\n\n"
        f"💎 Баланс: {format_number(db.get_balance(user.id))} MS\n\n"
        f"🎮 *СТАТИСТИКА:*\n┌ Игр: {games}\n├ Побед: {wins}\n├ Винрейт: {winrate:.1f}%\n├ Макс ставка: {format_number(data.get('biggest_bet', 0))} MS\n└ Макс выигрыш: {format_number(data.get('biggest_win', 0))} MS\n\n"
        f"🔗 Рефералов: {refs['total']} (активных: {refs['active']})\n🏅 Достижений: {achievements}\n🧾 Чеков: {cheque_stats['total_used']} | {format_number(cheque_stats['total_amount'])} MS",
        parse_mode='Markdown', reply_markup=get_main_keyboard(user.id)
    )

async def top_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    users = db.get_top_users(15)
    if not users:
        await update.message.reply_text("📭 Нет игроков!", parse_mode='Markdown')
        return
    text = "🏆 *ТОП 15 БОГАТЫХ* 🏆\n\n"
    medals = ["🥇", "🥈", "🥉", "📌", "📌", "📌", "📌", "📌", "📌", "📌", "📌", "📌", "📌", "📌", "📌"]
    for i, (uid, data) in enumerate(users):
        name = data.get('first_name', f'Игрок{uid[:6]}')
        text += f"{medals[i]} *{i+1}.* {name[:20]} — 💎 {format_number(data.get('balance', 0))} MS\n"
    await update.message.reply_text(text, parse_mode='Markdown', reply_markup=get_main_keyboard(update.effective_user.id))

async def bonus_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    data = db.get_user(user.id)
    now = datetime.now().timestamp()
    last = data.get('last_bonus', 0)
    if now - last < BONUS_COOLDOWN:
        remaining = BONUS_COOLDOWN - (now - last)
        minutes = int(remaining // 60)
        seconds = int(remaining % 60)
        await update.message.reply_text(f"⏰ *Бонус через {minutes} мин {seconds} сек*", parse_mode='Markdown')
        return
    db.update_balance(user.id, 2500)
    data['last_bonus'] = now
    db.save_data()
    await update.message.reply_text(f"🎁 *БОНУС ПОЛУЧЕН!* +2500 MS\n💰 Баланс: {format_number(db.get_balance(user.id))} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    result = db.claim_daily(user.id)
    if result["success"]:
        await update.message.reply_text(f"📅 *ЕЖЕДНЕВНЫЙ БОНУС!* +{format_number(result['reward'])} MS\n📊 Стрик: {result['streak']} дней", parse_mode='Markdown')
    else:
        remaining = result["remaining"]
        hours = int(remaining // 3600)
        minutes = int((remaining % 3600) // 60)
        await update.message.reply_text(f"⏰ *Следующий бонус через {hours} ч {minutes} мин*", parse_mode='Markdown')

async def achievements_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    unlocked = db.get_user(user.id).get('achievements', [])
    all_ach = {
        "first_win": "🥇 ПЕРВАЯ ПОБЕДА +500", "high_roller": "💎 ХАЙРОЛЛЕР +50000",
        "millionaire": "💰 МИЛЛИОНЕР +100000", "crash_master": "🚀 МАСТЕР КРАША +25000",
        "referral_king": "👑 КОРОЛЬ РЕФЕРАЛОВ +50000", "lucky": "🍀 ВЕЗУНЧИК +100000",
        "grinder": "⚙️ ТРУДЯГА +75000", "invincible": "🛡️ НЕПОБЕДИМЫЙ +50000",
        "level_10": "⭐ УРОВЕНЬ 10 +100000", "shopaholic": "🛍️ ШОПОГОЛИК +25000"
    }
    text = "🏅 *ДОСТИЖЕНИЯ* 🏅\n\n"
    for key, name in all_ach.items():
        text += f"{'✅' if key in unlocked else '⬜'} {name}\n"
    await update.message.reply_text(text, parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def referral_link_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    bot_username = context.bot.username
    link = f"https://t.me/{bot_username}?start=ref_{user.id}"
    await update.message.reply_text(f"🔗 *ТВОЯ РЕФЕРАЛЬНАЯ ССЫЛКА* 🔗\n\n`{link}`\n\n🎁 За каждого приглашенного +1000 MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def referrals_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    stats = db.get_referral_stats(user.id)
    text = f"🔗 *РЕФЕРАЛЫ*\n\n👥 Всего: {stats['total']}\n🎮 Активных: {stats['active']}\n💎 Заработано: {stats['total'] * 1000} MS\n\n🔗 Ссылка: /referral_link"
    await update.message.reply_text(text, parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def lastgame_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    last = db.get_last_game(user.id)
    if not last:
        await update.message.reply_text("📭 *Нет сыгранных игр!*", parse_mode='Markdown')
        return
    await update.message.reply_text(f"🎮 *ПОСЛЕДНЯЯ ИГРА*\n\n🎲 Игра: {last['game']}\n💰 Ставка: {format_number(last['bet'])} MS\n📊 Результат: {last['result']}\n⏰ Время: {datetime.fromtimestamp(last['time']).strftime('%H:%M:%S')}", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def fast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    if len(context.args) < 2:
        await update.message.reply_text("⚡ *БЫСТРАЯ ИГРА*\n\nФормат: `/fast [монетка/кубик/футбол] [сумма]`", parse_mode='Markdown')
        return
    game = context.args[0].lower()
    amount_str = context.args[1]
    balance = db.get_balance(user.id)
    bet = parse_amount(amount_str, balance)
    if bet <= 0 or bet > balance:
        await update.message.reply_text(f"❌ Недостаточно средств! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    if game == 'монетка':
        choice = random.choice(['орёл', 'решка'])
        await game50_fast(update, context, 'монетка', bet, choice)
    elif game == 'кубик':
        choice = random.choice(['больше', 'меньше'])
        await dice_game_fast(update, context, bet, choice)
    elif game == 'футбол':
        choice = random.choice(['гол', 'мимо'])
        await football_game_fast(update, context, bet, choice)
    else:
        await update.message.reply_text("❌ Доступно: монетка, кубик, футбол", parse_mode='Markdown')

async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    transactions = db.get_transactions(user.id, 15)
    if not transactions:
        await update.message.reply_text("📭 *История пуста*", parse_mode='Markdown')
        return
    text = "📜 *ИСТОРИЯ ТРАНЗАКЦИЙ* 📜\n\n"
    for t in transactions[:15]:
        emoji = "✅" if t['amount'] > 0 else "❌"
        sign = "+" if t['amount'] > 0 else ""
        text += f"{emoji} {t['type']}: {sign}{format_number(t['amount'])} MS\n"
    await update.message.reply_text(text, parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def quote_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    if not context.args:
        await update.message.reply_text("💬 *ПОДЕЛИТЬСЯ ВЫИГРЫШЕМ*\n\nФормат: `/quote [текст]`", parse_mode='Markdown')
        return
    text = " ".join(context.args)
    quote_id = db.create_quote(user.id, text, 0)
    await update.message.reply_text(
        f"💬 *ЦИТАТА СОЗДАНА!*\n\n"
        f"🆔 ID: `{quote_id}`\n"
        f"🔗 Ссылка: `t.me/{context.bot.username}?start=quote_{quote_id}`",
        parse_mode='Markdown'
    )

async def watch_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    if not context.args:
        await update.message.reply_text("👁️ *СЛЕЖЕНИЕ*\n\nФормат: `/watch @username`", parse_mode='Markdown')
        return
    target_name = context.args[0].replace("@", "")
    target_id = db.get_user_by_username(target_name)
    if not target_id:
        await update.message.reply_text(f"❌ Игрок @{target_name} не найден!", parse_mode='Markdown')
        return
    if db.add_to_watchlist(user.id, target_id):
        await update.message.reply_text(f"✅ *Вы следите за @{target_name}!*", parse_mode='Markdown')
    else:
        await update.message.reply_text(f"❌ Вы уже следите за @{target_name}!", parse_mode='Markdown')

async def clan_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    await update.message.reply_text(
        "🏰 *КЛАНЫ* 🏰\n\n"
        "/clan_create [название] — создать клан\n"
        "/clan_info — информация о клане\n"
        "/clan_join [название] — вступить в клан\n"
        "/clan_leave — выйти из клана",
        parse_mode='Markdown', reply_markup=get_clan_keyboard()
    )

async def clan_create_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if len(context.args) < 1:
        await update.message.reply_text("📝 `/clan_create [название]`", parse_mode='Markdown')
        return
    name = " ".join(context.args)[:20]
    result = db.create_clan(user.id, name)
    if result["success"]:
        await update.message.reply_text(f"🎉 *КЛАН {name} СОЗДАН!*", parse_mode='Markdown')
    else:
        reasons = {"exists": "Клан уже существует!", "already_in_clan": "Вы уже в клане!"}
        await update.message.reply_text(f"❌ {reasons.get(result['reason'], 'Ошибка!')}", parse_mode='Markdown')

async def clan_info_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    clan_name = db.get_user(user.id).get("clan")
    if not clan_name:
        await update.message.reply_text("❌ Вы не в клане!", parse_mode='Markdown')
        return
    clan = db.get_clan(clan_name)
    if not clan:
        await update.message.reply_text("❌ Клан не найден!", parse_mode='Markdown')
        return
    await update.message.reply_text(
        f"🏰 *КЛАН {clan_name}* 🏰\n\n"
        f"👑 Лидер: {clan['owner']}\n"
        f"👥 Участников: {len(clan['members'])}\n"
        f"💎 Казня: {format_number(clan['balance'])} MS\n"
        f"⭐ Уровень: {clan['level']} (EXP: {clan.get('exp',0)}/{clan['level']*1000})\n"
        f"🏆 Войн выиграно: {clan.get('wars_won',0)} | Проиграно: {clan.get('wars_lost',0)}",
        parse_mode='Markdown', reply_markup=get_main_keyboard(user.id)
    )

async def give_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    text = update.message.text.strip()
    if text.lower().startswith('дать '):
        text = text[5:].strip()
    else:
        return
    if not text:
        await update.message.reply_text("💎 *ПЕРЕВОД*\n\nФормат: `Дать [сумма] [@username]`\nИли ответь на сообщение и напиши `Дать [сумма]`", parse_mode='Markdown')
        return
    parts = text.split()
    if len(parts) < 2:
        await update.message.reply_text("❌ Неверный формат!\nПример: `Дать 1000 @username`", parse_mode='Markdown')
        return
    amount_str = parts[0]
    target_username = parts[1].replace("@", "")
    receiver_id = db.get_user_by_username(target_username)
    if not receiver_id:
        receiver_id = db.get_user_by_first_name_or_username(target_username)
    if not receiver_id:
        await update.message.reply_text(f"❌ Пользователь @{target_username} не найден!", parse_mode='Markdown')
        return
    if user.id == receiver_id:
        await update.message.reply_text("❌ Нельзя перевести самому себе!", parse_mode='Markdown')
        return
    sender_balance = db.get_balance(user.id)
    amount = parse_amount(amount_str, sender_balance)
    if amount <= 0:
        await update.message.reply_text(f"❌ Сумма должна быть больше 0! (ты ввел: {amount_str})", parse_mode='Markdown')
        return
    if amount > sender_balance:
        await update.message.reply_text(f"❌ Недостаточно средств!\n💰 Ваш баланс: {format_number(sender_balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -amount)
    db.update_balance(receiver_id, amount)
    db.add_transaction(user.id, "Перевод", -amount, f"Пользователю {target_username}")
    db.add_transaction(receiver_id, "Перевод", amount, f"От {user.first_name}")
    receiver_name = db.get_user(receiver_id).get('first_name', target_username)
    await update.message.reply_text(
        f"✨ *ПЕРЕВОД ВЫПОЛНЕН!* ✨\n\n"
        f"👤 Кому: {receiver_name}\n"
        f"💎 Сумма: {format_number(amount)} MS\n"
        f"💰 Ваш баланс: {format_number(db.get_balance(user.id))} MS",
        parse_mode='Markdown', reply_markup=get_main_keyboard(user.id)
    )

async def give_reply_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    reply = update.message.reply_to_message
    if not reply:
        return
    text = update.message.text.strip()
    if not text.lower().startswith('дать '):
        return
    amount_str = text[5:].strip()
    receiver_id = reply.from_user.id
    if user.id == receiver_id:
        await update.message.reply_text("❌ Нельзя себе!", parse_mode='Markdown')
        return
    balance = db.get_balance(user.id)
    amount = parse_amount(amount_str, balance)
    if amount <= 0:
        await update.message.reply_text("❌ Сумма > 0!", parse_mode='Markdown')
        return
    if amount > balance:
        await update.message.reply_text(f"❌ Недостаточно! Баланс: {format_number(balance)} MS", parse_mode='Markdown')
        return
    db.update_balance(user.id, -amount)
    db.update_balance(receiver_id, amount)
    db.add_transaction(user.id, "Перевод", -amount, f"Пользователю {reply.from_user.first_name}")
    db.add_transaction(receiver_id, "Перевод", amount, f"От {user.first_name}")
    await update.message.reply_text(
        f"✨ *ПЕРЕВОД ВЫПОЛНЕН!* ✨\n\n"
        f"👤 Кому: {reply.from_user.first_name}\n"
        f"💎 Сумма: {format_number(amount)} MS\n"
        f"💰 Ваш баланс: {format_number(db.get_balance(user.id))} MS",
        parse_mode='Markdown', reply_markup=get_main_keyboard(user.id)
    )

async def create_cheque_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    if len(context.args) < 2:
        await update.message.reply_text("🧾 *СОЗДАНИЕ ЧЕКА*\n\nФормат: `/createcheque [сумма] [активации]`\nПример: `/createcheque 1000 5`", parse_mode='Markdown')
        return
    amount = parse_amount(context.args[0], db.get_balance(user.id))
    activations = int(context.args[1])
    if amount <= 0 or activations <= 0 or activations > 100:
        await update.message.reply_text("❌ Сумма > 0, активации 1-100", parse_mode='Markdown')
        return
    code = db.create_cheque(user.id, amount, activations)
    if not code:
        await update.message.reply_text(f"❌ Недостаточно! Нужно: {format_number(amount * activations)} MS", parse_mode='Markdown')
        return
    link = f"https://t.me/{context.bot.username}?start=cheque_{code}"
    await update.message.reply_text(
        f"🎉 *ЧЕК СОЗДАН!*\n\n"
        f"💰 Сумма: {format_number(amount)} MS\n"
        f"👥 Активаций: {activations}\n"
        f"🔗 Ссылка: `{link}`",
        parse_mode='Markdown'
    )

async def use_cheque_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    if len(context.args) < 1:
        await update.message.reply_text("🧾 *АКТИВАЦИЯ ЧЕКА*\n\nФормат: `/usecheque [код]`", parse_mode='Markdown')
        return
    result = db.activate_cheque(user.id, context.args[0])
    if result["success"]:
        await update.message.reply_text(f"🎉 *ЧЕК АКТИВИРОВАН!*\n💎 +{format_number(result['amount'])} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    else:
        errors = {"not_found": "Не найден!", "expired": "Использован!", "already_used": "Вы уже активировали!"}
        await update.message.reply_text(f"❌ {errors.get(result['reason'], 'Ошибка!')}", parse_mode='Markdown')

async def activate_promo_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    code = update.message.text.strip().upper()
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    result = db.activate_promocode(user.id, code)
    if result["success"]:
        await update.message.reply_text(f"🎉 *ПРОМОКОД АКТИВИРОВАН!*\n💎 +{format_number(result['amount'])} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    else:
        errors = {"not_found": "Не найден!", "expired": "Исчерпан!", "already_used": "Вы уже использовали!"}
        await update.message.reply_text(f"❌ {errors.get(result['reason'], 'Ошибка!')}", parse_mode='Markdown')

# ---------- АДМИН КОМАНДЫ ----------
async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not context.args or context.args[0] != ADMIN_PASSWORD:
        await update.message.reply_text(f"👑 Пароль: /admin {ADMIN_PASSWORD}")
        return
    admin_sessions[str(user.id)] = True
    await update.message.reply_text("👑 *АДМИН ПАНЕЛЬ*", parse_mode='Markdown', reply_markup=get_admin_panel_keyboard())

async def admin_logout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if str(update.effective_user.id) in admin_sessions:
        del admin_sessions[str(update.effective_user.id)]
        await update.message.reply_text("👋 Вы вышли из админки.")
    else:
        await update.message.reply_text("❌ Вы не в админке.")

def admin_required(func):
    async def wrapper(update, context):
        if not admin_sessions.get(str(update.effective_user.id)):
            await update.message.reply_text("❌ Нет доступа! Войдите через /admin")
            return
        await func(update, context)
    return wrapper

@admin_required
async def admin_give(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2:
        await update.message.reply_text("📝 /give @username сумма")
        return
    target = context.args[0].replace("@", "")
    amount = parse_amount(context.args[1], 10**18)
    user_id = db.get_user_by_username(target)
    if not user_id:
        await update.message.reply_text("❌ Пользователь не найден")
        return
    db.update_balance(user_id, amount)
    await update.message.reply_text(f"✅ Выдано {format_number(amount)} MS")

@admin_required
async def admin_take(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2:
        await update.message.reply_text("📝 /take @username сумма")
        return
    target = context.args[0].replace("@", "")
    amount = parse_amount(context.args[1], 10**18)
    user_id = db.get_user_by_username(target)
    if not user_id:
        await update.message.reply_text("❌ Пользователь не найден")
        return
    db.update_balance(user_id, -amount)
    await update.message.reply_text(f"✅ Забрано {format_number(amount)} MS")

@admin_required
async def admin_create_promo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 3:
        await update.message.reply_text("📝 /createpromo название активации сумма")
        return
    code = context.args[0].upper()
    max_act = int(context.args[1])
    amount = parse_amount(context.args[2], 10**18)
    if db.create_promocode(code, max_act, amount):
        await update.message.reply_text(f"✅ Промокод {code} создан! Сумма: {format_number(amount)} MS")
    else:
        await update.message.reply_text("❌ Промокод уже существует!")

@admin_required
async def admin_del_promo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 1:
        await update.message.reply_text("📝 /delpromo название")
        return
    if db.delete_promocode(context.args[0].upper()):
        await update.message.reply_text("✅ Промокод удален!")
    else:
        await update.message.reply_text("❌ Не найден")

@admin_required
async def admin_list_promo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    promos = db.get_all_promocodes()
    if not promos:
        await update.message.reply_text("📭 Нет промокодов")
        return
    text = "📋 *ПРОМОКОДЫ*\n\n"
    for code, data in promos.items():
        text += f"┌ `{code}`\n├ 💰 {format_number(data['amount'])} MS\n├ 👥 {data['used_count']}/{data['max_activations']}\n└ {'✅' if data['used_count'] < data['max_activations'] else '❌'}\n\n"
    await update.message.reply_text(text, parse_mode='Markdown')

@admin_required
async def admin_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("📝 /ban @username")
        return
    user_id = db.get_user_by_username(context.args[0].replace("@", ""))
    if not user_id:
        await update.message.reply_text("❌ Не найден")
        return
    db.ban_user(user_id)
    await update.message.reply_text("🔨 Забанен!")

@admin_required
async def admin_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("📝 /unban @username")
        return
    user_id = db.get_user_by_username(context.args[0].replace("@", ""))
    if not user_id:
        await update.message.reply_text("❌ Не найден")
        return
    db.unban_user(user_id)
    await update.message.reply_text("🔓 Разбанен!")

@admin_required
async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    total = db.get_registered_count()
    banned = len(db.data["banned"])
    coins = sum(u.get('balance', 0) for u in db.data["users"].values())
    games = sum(u.get('games_played', 0) for u in db.data["users"].values())
    clans = len(db.data["clans"])
    await update.message.reply_text(
        f"📊 *СТАТИСТИКА*\n\n"
        f"👥 Игроков: {total}\n"
        f"🔨 В бане: {banned}\n"
        f"💎 Всего MS: {format_number(coins)}\n"
        f"🎮 Игр: {games}\n"
        f"🏰 Кланов: {clans}\n"
        f"🔥 Версия: {BOT_VERSION}",
        parse_mode='Markdown'
    )

@admin_required
async def bans_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not db.data["banned"]:
        await update.message.reply_text("🚫 Нет забаненных")
        return
    text = "🚫 *ЗАБАНЕННЫЕ*\n\n"
    for uid in db.data["banned"]:
        data = db.get_user_info(uid)
        name = data.get('first_name', uid) if data else uid
        text += f"• {name}\n"
    await update.message.reply_text(text, parse_mode='Markdown')

@admin_required
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("📢 /broadcast сообщение")
        return
    msg = " ".join(context.args)
    sent = 0
    for uid in db.get_all_users().keys():
        try:
            await context.bot.send_message(int(uid), f"📢 *РАССЫЛКА*\n\n{msg}", parse_mode='Markdown')
            sent += 1
            await asyncio.sleep(0.05)
        except:
            pass
    await update.message.reply_text(f"✅ Отправлено {sent} пользователям")

# ---------- ОБРАБОТЧИК ТЕКСТА И КНОПОК ----------
async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    text = update.message.text.strip()
    text_lower = text.lower()
    # Промокод
    code = text.upper()
    if len(code) <= 30 and code.isalnum():
        result = db.activate_promocode(user.id, code)
        if result["success"]:
            await update.message.reply_text(f"🎉 *ПРОМОКОД АКТИВИРОВАН!* +{format_number(result['amount'])} MS", parse_mode='Markdown')
            return
    # Угадай число
    if text_lower.isdigit() and 1 <= int(text_lower) <= 10:
        for gid, game in active_guess_games.items():
            if game["user_id"] == str(user.id) and game["status"] == "active":
                await guess_number_answer(update, context, gid, int(text_lower))
                return
    # Перевод в ответ
    if text_lower.startswith('дать ') and update.message.reply_to_message:
        await give_reply_command(update, context)
        return
    if text_lower.startswith('дать '):
        await give_command(update, context)
        return
    # Команды без /
    commands = {
        'баланс': balance_command, 'balance': balance_command,
        'профиль': profile_command, 'profile': profile_command,
        'топ': top_command, 'top': top_command,
        'бонус': bonus_command, 'bonus': bonus_command,
        'дейли': daily_command, 'daily': daily_command,
        'помощь': help_command, 'help': help_command,
        'дартс': darts_game, 'кубик': dice_game, 'кости': create_dice_game,
        'мины': mines_game, 'футбол': football_game, 'рулетка': russian_roulette_game,
        'краш': crash_game_command, 'монетка': lambda u,c: game50_handler(u,c,'монетка'),
        'дуэль': lambda u,c: game50_handler(u,c,'дуэль'), 'гонки': lambda u,c: game50_handler(u,c,'гонки'),
        'карта': lambda u,c: game50_handler(u,c,'карта'), 'кристалл': lambda u,c: game50_handler(u,c,'кристалл'),
        'угадай': guess_number_game, 'рулетка_евро': euro_roulette_game,
        'покер': poker_game, 'спорт': sport_bet,
        'уровень': level_info, 'level': level_info,
        'клан': clan_info_command, 'clan': clan_info_command,
        'clan_join': clan_join_command, 'clan_leave': clan_leave_command,
        'clan_war': clan_war_command
    }
    for cmd, handler in commands.items():
        if text_lower.startswith(cmd):
            await handler(update, context)
            return

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    data = query.data
    if db.is_banned(user.id):
        await query.edit_message_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    # Основные кнопки
    if data == 'balance':
        await query.edit_message_text(f"💎 *Баланс:* {format_number(db.get_balance(user.id))} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    elif data == 'bonus':
        await bonus_command(update, context)
    elif data == 'daily':
        await daily_command(update, context)
    elif data == 'profile':
        await profile_command(update, context)
    elif data == 'top15':
        await top_command(update, context)
    elif data == 'achievements':
        await achievements_command(update, context)
    elif data == 'help_info':
        await help_command(update, context)
    elif data == 'history_menu':
        await history_command(update, context)
    elif data == 'watchlist_menu':
        await query.edit_message_text("👁️ *ВОЧЛИСТ*\n/watch @username — следить за игроком", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    elif data == 'back_to_main':
        await query.edit_message_text(f"🌟 *ГЛАВНОЕ МЕНЮ*\n💎 Баланс: {format_number(db.get_balance(user.id))} MS", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    elif data == 'shop_menu':
        await shop_menu(update, context)
    elif data == 'level_info':
        await level_info(update, context)
    elif data == 'quests_menu':
        await quests_menu(update, context)
    elif data == 'clan_menu':
        await query.edit_message_text("🏰 *КЛАНЫ*", parse_mode='Markdown', reply_markup=get_clan_keyboard())
    elif data == 'clan_create':
        await query.edit_message_text("🏰 *СОЗДАТЬ КЛАН*\nФормат: `/clan_create [название]`", parse_mode='Markdown', reply_markup=get_clan_keyboard())
    elif data == 'clan_info':
        await clan_info_command(update, context)
    elif data == 'clan_join_menu':
        await clan_join_menu(update, context)
    elif data == 'clan_leave':
        await clan_leave_command(update, context)
    elif data == 'clan_war_menu':
        await clan_war_menu(update, context)
    elif data.startswith('buy_'):
        await buy_item(update, context, data[4:])
    elif data == 'cheques_menu':
        await query.edit_message_text("🧾 *СИСТЕМА ЧЕКОВ*", parse_mode='Markdown', reply_markup=get_cheques_keyboard())
    elif data == 'create_cheque':
        await query.edit_message_text("🧾 *СОЗДАТЬ ЧЕК*\nФормат: `/createcheque [сумма] [активации]`", parse_mode='Markdown', reply_markup=get_cheques_keyboard())
    elif data == 'activate_cheque':
        await query.edit_message_text("🧾 *АКТИВИРОВАТЬ ЧЕК*\nФормат: `/usecheque [код]`", parse_mode='Markdown', reply_markup=get_cheques_keyboard())
    elif data == 'my_cheques':
        cheques = db.get_my_cheques(user.id)
        if not cheques:
            await query.edit_message_text("📭 *У вас нет чеков*", parse_mode='Markdown', reply_markup=get_cheques_keyboard())
            return
        text = "🧾 *ВАШИ ЧЕКИ*\n\n"
        for ch in cheques:
            text += f"┌ `{ch['code']}`\n├ 💰 {format_number(ch['amount'])} MS\n└ ✅ {ch['used']}/{ch['max']}\n\n"
        await query.edit_message_text(text, parse_mode='Markdown', reply_markup=get_cheques_keyboard())
    elif data == 'cheque_stats':
        stats = db.get_cheque_stats(user.id)
        text = f"📊 *СТАТИСТИКА ЧЕКОВ*\n\n🧾 Активировано: {stats['total_used']}\n💎 Получено: {format_number(stats['total_amount'])} MS"
        await query.edit_message_text(text, parse_mode='Markdown', reply_markup=get_cheques_keyboard())
    elif data == 'activate_promo_menu':
        await query.edit_message_text("🎫 *АКТИВАЦИЯ ПРОМОКОДА*\nПросто отправьте код в чат!", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    elif data == 'admin_panel':
        if not admin_sessions.get(str(user.id)):
            await query.edit_message_text("❌ Нет доступа! /admin", parse_mode='Markdown')
            return
        await query.edit_message_text("👑 *АДМИН ПАНЕЛЬ*", parse_mode='Markdown', reply_markup=get_admin_panel_keyboard())
    elif data == 'admin_give':
        await query.edit_message_text("📝 `/give @username сумма`\nПример: `/give @user 10000`", parse_mode='Markdown', reply_markup=get_admin_panel_keyboard())
    elif data == 'admin_take':
        await query.edit_message_text("📝 `/take @username сумма`", parse_mode='Markdown', reply_markup=get_admin_panel_keyboard())
    elif data == 'admin_create_promo':
        await query.edit_message_text("📝 `/createpromo [название] [активации] [сумма]`", parse_mode='Markdown', reply_markup=get_admin_panel_keyboard())
    elif data == 'admin_list_promos':
        await admin_list_promo(update, context)
    elif data == 'admin_ban':
        await query.edit_message_text("📝 `/ban @username`", parse_mode='Markdown', reply_markup=get_admin_panel_keyboard())
    elif data == 'admin_unban':
        await query.edit_message_text("📝 `/unban @username`", parse_mode='Markdown', reply_markup=get_admin_panel_keyboard())
    elif data == 'admin_stats':
        await admin_stats(update, context)
    elif data == 'admin_bans':
        await bans_list(update, context)
    elif data == 'admin_broadcast':
        await query.edit_message_text("📢 `/broadcast сообщение`", parse_mode='Markdown', reply_markup=get_admin_panel_keyboard())
    elif data == 'admin_logout':
        if str(user.id) in admin_sessions:
            del admin_sessions[str(user.id)]
        await query.edit_message_text("👋 Вы вышли из админки.", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    # Игровые колбэки
    elif data.startswith('dice_join_'):
        await dice_join(update, context, data.replace('dice_join_', ''))
    elif data.startswith('dice_cancel_'):
        await dice_cancel(update, context, data.replace('dice_cancel_', ''))
    elif data.startswith('dice_cancel_game_'):
        await dice_cancel_game(update, context, data.replace('dice_cancel_game_', ''))
    elif data.startswith('dice_start_'):
        await dice_start(update, context, data.replace('dice_start_', ''))
    elif data.startswith('mines_reveal_'):
        parts = data.split('_')
        await mines_reveal(update, context, parts[2], int(parts[3]))
    elif data.startswith('mines_cashout_'):
        await mines_cashout(update, context, data.replace('mines_cashout_', ''))
    elif data.startswith('mines_exit_'):
        await mines_exit(update, context, data.replace('mines_exit_', ''))
    elif data.startswith('mines_noop_'):
        await mines_noop(update, context, data.replace('mines_noop_', ''))
    elif data.startswith('crash_launch_'):
        await crash_launch(update, context, data.replace('crash_launch_', ''))
    elif data.startswith('crash_cashout_'):
        await crash_cashout(update, context, data.replace('crash_cashout_', ''))
    elif data.startswith('crash_cancel_'):
        await crash_cancel(update, context, data.replace('crash_cancel_', ''))
    elif data.startswith('roulette_shoot_'):
        await roulette_shoot(update, context, data.replace('roulette_shoot_', ''))
    elif data.startswith('roulette_cancel_'):
        await roulette_cancel(update, context, data.replace('roulette_cancel_', ''))
    else:
        await query.edit_message_text("⚠️ Неизвестная команда", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def shop_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("🛒 *МАГАЗИН* 🛒\n\nВыберите предмет для покупки:", parse_mode='Markdown', reply_markup=get_shop_keyboard())

async def buy_item(update: Update, context: ContextTypes.DEFAULT_TYPE, item_id: str):
    query = update.callback_query
    user = query.from_user
    result = db.buy_item(user.id, item_id)
    if result["success"]:
        await query.answer(f"✅ Куплено: {result['item']['name']}!")
        await query.edit_message_text(f"✅ *Покупка успешна!*\n{result['item']['name']} добавлен в инвентарь.", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))
    else:
        errors = {"not_found": "Товар не найден", "no_money": "Недостаточно MS"}
        await query.answer(f"❌ {errors.get(result['reason'], 'Ошибка')}", show_alert=True)

async def level_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if db.is_banned(user.id):
        await update.message.reply_text("🔨 Вы заблокированы!", parse_mode='Markdown')
        return
    level_info = db.get_level_info(user.id)
    await update.message.reply_text(f"📈 *ВАШ УРОВЕНЬ* 📈\n\nУровень: {level_info['level']}\nXP: {level_info['xp']}/{level_info['required']}\nПрогресс: {level_info['progress']*100:.1f}%\n\nЗа каждый уровень вы получаете +5000 MS!", parse_mode='Markdown', reply_markup=get_main_keyboard(user.id))

async def quests_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("📋 *ЕЖЕДНЕВНЫЕ ЗАДАНИЯ* 📋\n\nВыполняйте задания и получайте награды!", parse_mode='Markdown', reply_markup=get_quests_keyboard(query.from_user.id))

async def clan_join_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("🏰 *ВСТУПИТЬ В КЛАН*\n\nОтправь название клана командой:\n`/clan_join [название]`", parse_mode='Markdown', reply_markup=get_clan_keyboard())

async def clan_war_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("⚔️ *КЛАНОВАЯ ВОЙНА*\n\nФормат: `/clan_war [клан_соперник] [ставка]`\nКлан с большим балансом побеждает!", parse_mode='Markdown', reply_markup=get_clan_keyboard())

async def clan_leave_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    result = db.leave_clan(user.id)
    if result["success"]:
        await update.message.reply_text("🚪 Вы вышли из клана.", parse_mode='Markdown')
    else:
        reasons = {"not_in_clan": "Вы не в клане", "clan_not_found": "Клан не найден", "not_member": "Ошибка", "not_owner_cant_leave": "Вы владелец, передайте лидерство или распустите клан"}
        await update.message.reply_text(f"❌ {reasons.get(result['reason'], 'Ошибка')}", parse_mode='Markdown')

async def clan_join_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 1:
        await update.message.reply_text("📝 `/clan_join [название]`", parse_mode='Markdown')
        return
    clan_name = " ".join(context.args)
    result = db.join_clan(update.effective_user.id, clan_name)
    if result["success"]:
        await update.message.reply_text(f"🎉 Вы вступили в клан {clan_name}!", parse_mode='Markdown')
    else:
        reasons = {"not_found": "Клан не найден", "already_member": "Вы уже в этом клане", "already_in_clan": "Вы уже в другом клане"}
        await update.message.reply_text(f"❌ {reasons.get(result['reason'], 'Ошибка')}", parse_mode='Markdown')

async def clan_war_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if len(context.args) < 2:
        await update.message.reply_text("📝 `/clan_war [клан_соперник] [ставка]`", parse_mode='Markdown')
        return
    enemy_clan = context.args[0]
    bet = parse_amount(context.args[1], 10**18)
    user_clan = db.get_user(user.id).get("clan")
    if not user_clan:
        await update.message.reply_text("❌ Вы не в клане!", parse_mode='Markdown')
        return
    result = db.start_clan_war(user_clan, enemy_clan, bet)
    if result["success"]:
        await update.message.reply_text(f"⚔️ *ВОЙНА НАЧАТА!* {user_clan} vs {enemy_clan}\nСтавка: {format_number(bet)} MS\nПобедитель забирает банк!", parse_mode='Markdown')
        async def resolve_war():
            await asyncio.sleep(10)
            clan1 = db.get_clan(user_clan)
            clan2 = db.get_clan(enemy_clan)
            if clan1 and clan2:
                winner = user_clan if clan1["balance"] > clan2["balance"] else enemy_clan
                db.end_clan_war(result["war_id"], winner)
                await update.message.reply_text(f"⚔️ *ВОЙНА ЗАВЕРШЕНА!* Победитель: {winner}", parse_mode='Markdown')
        asyncio.create_task(resolve_war())
    else:
        reasons = {"clan_not_found": "Клан не найден", "not_enough_money": "Недостаточно средств у клана"}
        await update.message.reply_text(f"❌ {reasons.get(result['reason'], 'Ошибка')}", parse_mode='Markdown')

# ---------- ЗАПУСК ----------
def main():
    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("balance", balance_command))
    application.add_handler(CommandHandler("profile", profile_command))
    application.add_handler(CommandHandler("top", top_command))
    application.add_handler(CommandHandler("bonus", bonus_command))
    application.add_handler(CommandHandler("daily", daily_command))
    application.add_handler(CommandHandler("achievements", achievements_command))
    application.add_handler(CommandHandler("referral_link", referral_link_command))
    application.add_handler(CommandHandler("referrals", referrals_command))
    application.add_handler(CommandHandler("lastgame", lastgame_command))
    application.add_handler(CommandHandler("fast", fast_command))
    application.add_handler(CommandHandler("history", history_command))
    application.add_handler(CommandHandler("quote", quote_command))
    application.add_handler(CommandHandler("watch", watch_command))
    application.add_handler(CommandHandler("clan", clan_command))
    application.add_handler(CommandHandler("clan_create", clan_create_command))
    application.add_handler(CommandHandler("clan_info", clan_info_command))
    application.add_handler(CommandHandler("createcheque", create_cheque_command))
    application.add_handler(CommandHandler("usecheque", use_cheque_command))
    application.add_handler(CommandHandler("admin", admin_command))
    application.add_handler(CommandHandler("admin_logout", admin_logout))
    application.add_handler(CommandHandler("give", admin_give))
    application.add_handler(CommandHandler("take", admin_take))
    application.add_handler(CommandHandler("createpromo", admin_create_promo))
    application.add_handler(CommandHandler("delpromo", admin_del_promo))
    application.add_handler(CommandHandler("listpromo", admin_list_promo))
    application.add_handler(CommandHandler("ban", admin_ban))
    application.add_handler(CommandHandler("unban", admin_unban))
    application.add_handler(CommandHandler("admin_stats", admin_stats))
    application.add_handler(CommandHandler("bans_list", bans_list))
    application.add_handler(CommandHandler("broadcast", broadcast))
    application.add_handler(CommandHandler("level", level_info))
    application.add_handler(CommandHandler("shop", shop_menu))
    application.add_handler(CommandHandler("quests", quests_menu))
    application.add_handler(CommandHandler("clan_join", clan_join_command))
    application.add_handler(CommandHandler("clan_leave", clan_leave_command))
    application.add_handler(CommandHandler("clan_war", clan_war_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    application.add_handler(CallbackQueryHandler(button_handler))
    print("=" * 60)
    print(f"🤖 {BOT_NAME} v{BOT_VERSION} ЗАПУЩЕН! (полная версия v4.3 + v5.0)")
    print(f"👑 Админ пароль: {ADMIN_PASSWORD}")
    print(f"🎮 Игры: дартс, кубик, мультиплеер, мины, футбол, рулетка, краш, 50/50, угадай, рулетка_евро, покер, спорт")
    print(f"🛒 Магазин, уровни, квесты, клановые войны")
    print("=" * 60)
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()