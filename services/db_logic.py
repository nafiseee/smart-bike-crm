# services/db_logic.py
import logging
import json
from datetime import datetime,timedelta
from typing import Any, Dict, List, Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient
from decouple import config
logger = logging.getLogger("BOT_APP")
class DatabaseRepository:
    def __init__(self, uri: str, db_name: str = "telegram_bot"):
        self.client = AsyncIOMotorClient(uri)
        self.db = self.client[db_name]
        
        # Основные коллекции
        self.electro = self.db.electro
        self.mechanical = self.db.mechanical
        self.akb = self.db.akb
        
        # Вспомогательные коллекции
        self.mechanics = self.db.mechanics
        self.counters = self.db.counters
        self.messages = self.db.messages
        self.search_logs = self.db.search_logs
    #куда посылатьбудем
    def _get_collection_by_type(self, data: Dict[str, Any]):
        bike_type = data.get("m_or_e") or data.get("work_type")
        if bike_type == "Электро":
            return self.electro
        elif bike_type == "Механика":
            return self.mechanical
        elif "akb" in data or "akb_id" in data or bike_type == "🔋 Аккумулятор":
            return self.akb
        return self.electro


    async def get_active_mechanic(self, tg_id: int) -> Optional[Dict[str, Any]]:
        mech = await self.mechanics.find_one({"telegram_id": tg_id, "is_active": True})
        return dict(mech) if mech else None

    async def get_user_name(self, tg_id: int, static_admins: Dict[int, Dict[str, Any]]) -> str:
        if tg_id in static_admins:
            return static_admins[tg_id]["name"]
        
        mech = await self.mechanics.find_one({"telegram_id": tg_id})
        if mech and "name" in mech:
            return mech["name"]
            
        return f"Мастер_{tg_id}"

    async def hire_mechanic(self, tg_id: int, name: str, branch: str, hired_by_id: int) -> bool:
        await self.mechanics.update_one(
            {"telegram_id": tg_id},
            {"$set": {
                "telegram_id": tg_id,
                "name": name,
                "branch": branch,
                "hired_by": hired_by_id,
                "is_active": True
            }},
            upsert=True
        )
        return True

    async def dehire_mechanic(self, tg_id: int) -> bool:
        result = await self.mechanics.update_one(
            {"telegram_id": tg_id},
            {"$set": {"is_active": False}} #не удаляем а деактивируем
        )
        return result.modified_count > 0

    async def get_active_mechanics_by_branch(self, branch: str) -> List[Dict[str, Any]]:
        query = {"is_active": True} if branch == "ALL" else {"is_active": True, "branch": branch}
        return await self.mechanics.find(query).to_list(length=None)


    async def generate_global_id(self) -> str:
        counter_doc = await self.counters.find_one_and_update(
            {"_id": "repairs_global_sequence"},
            {"$inc": {"seq": 1}},
            upsert=True
        )
        current_num = (counter_doc.get("seq", 0) if counter_doc else 0) + 1
        return f"ORD-{100000 + current_num}"

    async def save_repair(self, data: Dict[str, Any]) -> str:
        collection = self._get_collection_by_type(data)
        
        if "_id" in data:
            await self.delete_repair(data)

        if not data.get("global_id"):
            data["global_id"] = await self.generate_global_id()

        lines = data.get("order_lines", [])
        data["sum_norm_time"] = round(sum(float(l.get("norm_time") or 0.0) for l in lines), 2)

        
        await self._log_ml_telemetry(data, lines)

        # Очищаем словарь от временных переменных FSM
        to_delete = [
            "works_count", "spares_variant", "a", "last_group", "_id", "msg", 
            "msg_id", "q", "last_raw_query", "last_bm25_result", 
            "search_history", "deleted_works", "wizard_queue", "wizard_step",
            "current_step_offered", "current_step_selected", "pending_spare_name",
            "target_work_idx_for_spare"
        ]
        clean_data = {k: v for k, v in data.items() if k not in to_delete}

        logger.info("\n" + "💾"*25)
        logger.info(f"[MONGODB] СОХРАНЕНИЕ НАРЯДА: {clean_data.get('global_id')}")
        logger.info(f"Коллекция: {collection.name}")
        logger.info(f"Мастер: {clean_data.get('employer_name')} | Часы: {clean_data.get('sum_norm_time')}")
        logger.info(f"Итоговый словарь: {clean_data}")

        await collection.insert_one(clean_data)
        return data["global_id"]

    async def _log_ml_telemetry(self, data: Dict[str, Any], lines: List[Dict[str, Any]]):
        search_history = data.get("search_history", [])
        if not search_history and data.get("last_raw_query"):
            search_history = [{
                "raw_query": data.get("last_raw_query"),
                "bm25_predicted": data.get("last_bm25_result", [])
            }]

        if not search_history:
            return

        final_works = [line.get("work_name") for line in lines]
        deleted_works = data.get("deleted_works", [])

        for session in search_history:
            log_entry = {
                "timestamp": (datetime.now() + timedelta(hours=0)).strftime("%Y-%m-%d %H:%M:%S"),
                "global_id": data.get("global_id"),
                "branch": data.get("branch", "UNKNOWN"),
                "mechanic_id": data.get("user_id"),
                "bike_type": data.get("m_or_e"),
                "raw_input": session.get("raw_query"),
                "bm25_predicted": session.get("bm25_predicted", []),
                "final_ticket_works": final_works,
                "explicitly_deleted": deleted_works
            }
            
            logger.info(
                f"логи \n"
                f"Запрос мастера: «{log_entry['raw_input']}»\n"
                f"Выдал BM25:    {log_entry['bm25_predicted']}\n"
                f"Осталось в чеке: {log_entry['final_ticket_works']}\n"
                f"Удалено руками: {log_entry['explicitly_deleted']}\n"
            )

            await self.search_logs.insert_one(log_entry)

    async def delete_repair(self, data: Dict[str, Any]) -> bool:
        collection = self._get_collection_by_type(data)
        query = {}

        if "_id" in data:
            if isinstance(data["_id"], ObjectId):
                query["_id"] = data["_id"]
            else:
                try:
                    query["_id"] = ObjectId(str(data["_id"]))
                except Exception:
                    pass

        if not query and data.get("global_id"):
            query["global_id"] = data["global_id"]

        if not query:
            return False

        result = await collection.delete_one(query)
        if result.deleted_count > 0:
            return True
            
        if data.get("global_id"):
            fallback = await collection.delete_one({"global_id": data["global_id"]})
            return fallback.deleted_count > 0

        return False

    async def find_repair_by_ord(self, gid: str) -> Optional[Dict[str, Any]]:
        for coll in (self.electro, self.mechanical, self.akb):
            doc = await coll.find_one({"global_id": gid})
            if doc:
                return dict(doc)
        return None

    async def get_latest_repairs(self, branch: str = "ALL", limit: int = 15) -> List[Dict[str, Any]]:
        query = {} if branch == "ALL" else {"branch": branch}
        combined = []
        
        for coll in (self.electro, self.mechanical, self.akb):
            cursor = coll.find(query).sort("_id", -1).limit(limit)
            docs = await cursor.to_list(length=limit)
            combined.extend(docs)

        combined.sort(key=lambda x: x["_id"], reverse=True)
        return combined[:limit]

    async def get_pred_iot(self, b_id: str, b_model: str) -> List[str]:
        pipeline = [
            {"$match": {"b_id": b_id, "b_model": b_model}},
            {"$sort": {"start_time": -1}},
            {"$group": {"_id": "$iot_id", "latest_date": {"$first": "$start_time"}}},
            {"$sort": {"latest_date": -1}}
        ]
        result = await self.electro.aggregate(pipeline).to_list(length=None)
        return [f"iot:|{item['_id']}|date:{item['latest_date'].split(' ')[0]}" for item in result]

    async def get_act_ids(self) -> List[str]:
        docs = await self.electro.find({"act_id": {"$exists": True}}).to_list(length=None)
        return [str(d["act_id"]) for d in docs if d.get("act_id")]

    # =====================================================================
    # статсика и вывод
    # =====================================================================

    async def _sum_coll_hours(self, collection, query: Dict[str, Any]) -> float:
        docs = await collection.find(query).to_list(length=None)
        return sum(float(d.get("sum_norm_time") or 0.0) for d in docs)

    async def get_user_norm_hours(self, user_id: int, start_str: str = None, end_str: str = None) -> float:
        if start_str and end_str:
            query = {"user_id": user_id, "start_time": {"$gte": f"{start_str} 00:00:00", "$lte": f"{end_str} 23:59:59"}}
        else:
            now = datetime.now()
            start_today = now.replace(hour=0, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")
            end_today = now.replace(hour=23, minute=59, second=59).strftime("%Y-%m-%d %H:%M:%S")
            query = {"user_id": user_id, "start_time": {"$gte": start_today, "$lt": end_today}}

        total = (await self._sum_coll_hours(self.electro, query) +
                 await self._sum_coll_hours(self.mechanical, query) +
                 await self._sum_coll_hours(self.akb, query))
        return round(total, 1)

    async def get_today_branch_stats(self, target_branch: str = "ALL") -> Dict[str, float]:
        now = datetime.now()
        start_str = now.replace(hour=0, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")
        
        match_query = {
            "start_time": {"$gte": start_str},
            "status": {"$ne": "in_progress"}
        }
        if target_branch != "ALL":
            match_query["branch"] = target_branch

        pipeline = [
            {"$match": match_query},
            {"$group": {"_id": "$branch", "total_hours": {"$sum": "$sum_norm_time"}}}
        ]
        
        results = {}
        for coll in [self.electro, self.mechanical, self.akb]:
            async for doc in coll.aggregate(pipeline):
                branch = doc["_id"] or "Неизвестный филиал"
                results[branch] = results.get(branch, 0.0) + doc["total_hours"]
        return results

    async def get_today_types_stats(self, target_branch: str = "ALL") -> Dict[str, int]:
        now = datetime.now()
        start_str = now.replace(hour=0, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")
        
        match_query = {
            "start_time": {"$gte": start_str},
            "status": {"$ne": "in_progress"}
        }
        if target_branch != "ALL":
            match_query["branch"] = target_branch

        pipeline = [
            {"$match": match_query},
            {"$group": {"_id": "$work_type", "count": {"$sum": 1}}}
        ]
        
        results = {}
        for coll in [self.electro, self.mechanical, self.akb]:
            async for doc in coll.aggregate(pipeline):
                wtype = doc["_id"] or "Прочее"
                results[wtype] = results.get(wtype, 0) + doc["count"]
        return results

    async def get_raw_repairs_for_period(self, start_str: str, target_branch: str = "ALL") -> List[Dict[str, Any]]:
        query = {
            "start_time": {"$gte": start_str},
            "status": {"$ne": "in_progress"}
        }
        if target_branch != "ALL":
            query["branch"] = target_branch

        all_docs = []
        for coll in [self.electro, self.mechanical, self.akb]:
            docs = await coll.find(query).to_list(length=None)
            all_docs.extend(docs)
            
        all_docs.sort(key=lambda x: x.get("start_time", ""))
        return all_docs

    async def save_message_log(self, message_dict: Dict[str, Any]):
        await self.messages.insert_one(message_dict)
    async def get_advanced_dashboard_stats(self, target_branch: str = "ALL") -> dict:
        now = datetime.now()
        start_str = now.replace(hour=0, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")
        
        match_query = {
            "start_time": {"$gte": start_str},
            "status": {"$ne": "in_progress"}
        }
        if target_branch != "ALL":
            match_query["branch"] = target_branch

        mechanics_pipeline = [
            {"$match": match_query},
            {"$group": {"_id": "$employer_name", "hours": {"$sum": "$sum_norm_time"}, "count": {"$sum": 1}}}
        ]
        spares_pipeline = [
            {"$match": match_query},
            {"$unwind": "$order_lines"},
            {"$unwind": "$order_lines.attached_spares"},
            {"$group": {"_id": "$order_lines.attached_spares", "used_count": {"$sum": 1}}}
        ]

        raw_mechs, raw_spares = {}, {}
        total_hours, total_bikes = 0.0, 0

        for coll in [self.electro, self.mechanical, self.akb]:
            # Мастера
            async for doc in coll.aggregate(mechanics_pipeline):
                name = doc["_id"].split()[0] if doc["_id"] else "Неизвестный"
                if name not in raw_mechs:
                    raw_mechs[name] = {"hours": 0.0, "count": 0}
                raw_mechs[name]["hours"] += doc["hours"]
                raw_mechs[name]["count"] += doc["count"]
            
            async for doc in coll.aggregate(spares_pipeline):
                spare = doc["_id"]
                raw_spares[spare] = raw_spares.get(spare, 0) + doc["used_count"]

            cursor = coll.aggregate([{"$match": match_query}, {"$group": {"_id": None, "h": {"$sum": "$sum_norm_time"}, "c": {"$sum": 1}}}])
            async for doc in cursor:
                total_hours += doc["h"]
                total_bikes += doc["c"]

        # Сортируем ТОП-3
        top_mechanics = [{"name": k, "hours": v["hours"], "count": v["count"]} for k, v in raw_mechs.items()]
        top_mechanics = sorted(top_mechanics, key=lambda x: x["hours"], reverse=True)[:3]
        
        top_spares = [{"spare": k, "count": v} for k, v in raw_spares.items()]
        top_spares = sorted(top_spares, key=lambda x: x["count"], reverse=True)[:3]

        return {
            "top_mechanics": top_mechanics,
            "top_spares": top_spares,
            "total_hours": total_hours,
            "total_bikes": total_bikes,
            "avg_time": round(total_hours / total_bikes, 1) if total_bikes > 0 else 0
        }

MONGO_URI = config("MONGO_URI", default="mongodb://localhost:27017/")
db = DatabaseRepository(uri=MONGO_URI)