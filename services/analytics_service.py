import io
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from texts import *
from services.db_logic import db

#генеарция графиков загрузки филиалчика. подумать над стилем
async def generate_branches_chart() -> Optional[io.BytesIO]:
    now = datetime.now()
    start_str = (now - timedelta(days=14)).strftime("%Y-%m-%d %H:%M:%S")

    raw_data = []
    repairs = await db.get_raw_repairs_for_period(start_str, target_branch="ALL")
    
    for doc in repairs:
        branch = doc.get("branch", "Неизвестно")
        st = doc.get("start_time", "")
        dt_str = st.split()[0] if isinstance(st, str) and st else None
        if dt_str:
            raw_data.append({"date": dt_str, "branch": branch})

    if not raw_data:
        return None

    df_chart = pd.DataFrame(raw_data)
    pivot = df_chart.groupby(["date", "branch"]).size().unstack(fill_value=0)

    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(10, 5), dpi=160)
    pivot.plot(kind="line", marker="o", ax=ax, linewidth=2.5, colormap="cool")

    ax.set_title("ДИНАМИКА ЗАГРУЗКИ ФИЛИАЛОВ (14 ДНЕЙ)", fontsize=13, pad=15, color="#00FFCC", fontweight="bold")
    ax.set_xlabel("Дата", labelpad=10, color="#888888")
    ax.set_ylabel("Кол-во принятых байков", labelpad=10, color="#888888")
    ax.grid(True, linestyle="--", alpha=0.2)
    ax.legend(title="Филиал", facecolor="#111111", edgecolor="#333333")
    
    plt.xticks(rotation=30)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", facecolor="#0d0d0d")
    buf.seek(0)
    
    plt.close(fig)
    return buf

#текстом наряды, сделать более читабельным
async def generate_text_tickets_archive(target_branch: str, days: int) -> Optional[io.BytesIO]:
    start_str = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    repairs = await db.get_raw_repairs_for_period(start_str, target_branch)

    if not repairs:
        return None

    grouped = {}
    for doc in repairs:
        st = doc.get("start_time", "")
        date_key = st.split()[0] if st else "Неизвестная дата"
        grouped.setdefault(date_key, []).append(doc)

    lines = [
        "ВЫГРУЗКА НАРЯДОВ ДЛЯ РУЧНОГО ПЕРЕНОСА",
        f"Филиал: {target_branch.upper()}",
        f"Период: последние {days} дней\n"
    ]

    for date_key in sorted(grouped.keys()):
        lines.extend([f"\n{'='*50}", f"📅 ДАТА: {date_key}", f"{'='*50}\n"])
        
        for doc in grouped[date_key]:
            gid = doc.get("global_id", "Б/Н")
            master = doc.get("employer_name", "Неизвестен").split()[0]
            client = doc.get("full_name", "Не указан")
            phone = doc.get("phone_number", "-")
            act = doc.get("act_id", "-")
            
            bike = f"{doc.get('b_model', '')} {doc.get('b_id', '')}".strip()
            if not bike and doc.get("work_type") == "🔋 Аккумулятор":
                bike = f"АКБ: {doc.get('akb_id', '')}"

            lines.extend([
                f"🏷 Наряд: {gid}",
                f"👨‍🔧 Мастер: {master}",
                f"👤 Клиент: {client} | Тел: {phone} | Акт: {act}",
                f"🚲 Байк: {bike}" if bike else "",
                "🛠 Выполненные работы:"
            ])

            for idx, line in enumerate(doc.get("order_lines", []), 1):
                lines.append(f"   {idx}| {line.get('work_name', '')}")
                for spare in line.get("attached_spares", []):
                    lines.append(f"      ↳ 📦 {spare}")

            lines.extend([f"⏱ Норма-часы: {round(doc.get('sum_norm_time', 0.0), 1)}", "-" * 40])

    buf = io.BytesIO("\n".join([l for l in lines if l is not None]).encode("utf-8"))
    return buf

# для показа 1Снику ввиде json Обьекта ремонта
def build_crm_json_spec(doc: Dict[str, Any]) -> str:
    clean_lines = [
        {
            "work_name": str(line.get("work_name", "")),
            "norm_hours": float(line.get("norm_time") or 0.0),
            "attached_spares": list(line.get("attached_spares", []))
        }
        for line in doc.get("order_lines", [])
    ]

    spec_payload = {
        "schema_version": "2.0",
        "global_id": str(doc.get("global_id", "ORD-UNKNOWN")),
        "meta": {
            "created_at": str(doc.get("start_time", "")),
            "closed_at": str(doc.get("end_time", "")),
            "branch": str(doc.get("branch", "UNKNOWN")),
            "work_category": str(doc.get("work_type", ""))
        },
        "staff": {
            "mechanic_tg_id": int(doc.get("user_id", 0)),
            "mechanic_name": str(doc.get("employer_name", ""))
        },
        "client": {
            "full_name": str(doc.get("full_name", "")),
            "phone": str(doc.get("phone_number", "")),
            "act_number": str(doc.get("act_id", ""))
        },
        "device": {
            "type": str(doc.get("m_or_e", "")),
            "model": str(doc.get("b_model", "")),
            "number": str(doc.get("b_id", "")),
            "iot_id": str(doc.get("iot_id", ""))
        },
        "execution": {
            "total_norm_hours": float(doc.get("sum_norm_time") or 0.0),
            "order_lines": clean_lines
        }
    }
    return json.dumps(spec_payload, ensure_ascii=False, indent=2)

# выгрузка всех эксель. нахуя надо но пока для показа пусть будет.
async def export_all_excels_to_buffers() -> Dict[str, io.BytesIO]:
    buffers = {}
    for coll_name, coll_obj in [("electro", db.electro), ("mechanical", db.mechanical), ("akb", db.akb)]:
        docs = await coll_obj.find().to_list(length=None)
        if not docs:
            continue
        df_export = pd.DataFrame([dict(d) for d in docs])
        if "_id" in df_export.columns:
            df_export = df_export.drop("_id", axis=1)
            
        buf = io.BytesIO()
        df_export.to_excel(buf, index=False)
        buf.seek(0)
        buffers[f"{coll_name}.xlsx"] = buf
        
    return buffers

# формирование текстика статистики для масстера
async def get_user_shift_summary(user_id: int, daily_norm: float = 8.0) -> str:
    from texts import TEXT_NORM_HOURS_ENRICHED
    
    now = datetime.now()
    start_today = now.replace(hour=0, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")
    end_today = now.replace(hour=23, minute=59, second=59).strftime("%Y-%m-%d %H:%M:%S")
    query = {
        "user_id": user_id, 
        "start_time": {"$gte": start_today, "$lt": end_today},
        "status": {"$ne": "in_progress"}  # <--- ДОБАВИЛИ ФИЛЬТР ЧЕРНОВИКОВ
    }

    total_h = 0.0
    total_cnt = 0
    to_cnt = 0
    client_cnt = 0
    breakdown_lines = []

    collections_map = {
        "⚡ Электро": db.electro,
        "🔩 Механика": db.mechanical,
        "🔋 Аккумуляторы": db.akb
    }

    for label, coll in collections_map.items():
        # Добавляем "work_type": 1 в проекцию, чтобы база вернула тип анкеты
        docs = await coll.find(query, {"sum_norm_time": 1, "work_type": 1}).to_list(length=None)
        count = len(docs)
        hours = sum(float(d.get("sum_norm_time") or 0.0) for d in docs)
        
        if count > 0:
            breakdown_lines.append(f"  {label}: <b>{round(hours, 1)} ч.</b> <i>({count} шт.)</i>")
            total_h += hours
            total_cnt += count
            
            # Считаем, сколько из этих нарядов были ТО, а сколько Клиентскими
            for d in docs:
                wt = d.get("work_type", "")
                if "Техническое" in wt or "🛠️" in wt:
                    to_cnt += 1
                elif "Клиентский" in wt or "🔧" in wt:
                    client_cnt += 1

    if total_cnt == 0:
        return "📭 <b>За сегодня пока нет закрытых нарядов.</b>\nСамое время взять первый байк в работу!"

    total_h = round(total_h, 1)
    progress_pct = min(int((total_h / daily_norm) * 100), 100)
    filled = progress_pct // 10
    bar = "█" * filled + "░" * (10 - filled)

    if total_h >= daily_norm:
        motivation = "🔥 <b>План на смену выполнен! Красавчик!</b>"
    else:
        left = round(daily_norm - total_h, 1)
        motivation = f"💪 До выполнения плана осталось: <b>{left} ч.</b>"

    return TEXT_NORM_HOURS_ENRICHED.format(
        total_h=total_h,
        daily_norm=daily_norm,
        bar=bar,
        progress_pct=progress_pct,
        total_cnt=total_cnt,
        to_cnt=to_cnt,
        client_cnt=client_cnt,
        breakdown_text="\n".join(breakdown_lines),
    )
async def get_unified_dashboard_text(branch: str) -> str:

    adv_stats = await db.get_advanced_dashboard_stats(branch)
    types_stats = await db.get_today_types_stats(branch)
    
    total_hours = adv_stats["total_hours"]
    total_bikes = adv_stats["total_bikes"]
    
    # Верстаем шапку и главные показатели
    text = TEXT_DASHBOARD_HEADER.format(branch=branch.upper(), time=datetime.now().strftime('%H:%M'))
    text += TEXT_DASHBOARD_MAIN_STATS.format(
        total_hours=round(total_hours, 1),
        total_bikes=total_bikes,
        avg_time=adv_stats['avg_time']
    )
    
    # Верстаем лидеров
    text += TEXT_DASHBOARD_TOP_MECHS_TITLE
    if adv_stats["top_mechanics"]:
        medals = ["🥇", "🥈", "🥉"]
        for i, mech in enumerate(adv_stats["top_mechanics"]):
            medal = medals[i] if i < len(medals) else "🏅"
            text += TEXT_DASHBOARD_TOP_MECHS_ITEM.format(
                medal=medal, name=mech['name'], hours=round(mech['hours'], 1), count=mech['count']
            )
    else:
        text += TEXT_DASHBOARD_NO_DATA
        
    # Верстаем запчасти
    text += TEXT_DASHBOARD_TOP_SPARES_TITLE
    if adv_stats["top_spares"]:
        for i, spare in enumerate(adv_stats["top_spares"]):
            char = "└" if i == len(adv_stats["top_spares"]) - 1 else "├"
            text += TEXT_DASHBOARD_TOP_SPARES_ITEM.format(char=char, spare=spare['spare'], count=spare['count'])
    else:
        text += TEXT_DASHBOARD_NO_SPARES

    # Верстаем структуру ремонтов
    text += TEXT_DASHBOARD_TYPES_TITLE
    if types_stats:
        for i, (w_type, count) in enumerate(types_stats.items()):
            pct = round((count / total_bikes) * 100) if total_bikes > 0 else 0
            char = "└" if i == len(types_stats) - 1 else "├"
            text += TEXT_DASHBOARD_TYPES_ITEM.format(char=char, w_type=w_type, count=count, pct=pct)
    else:
        text += TEXT_DASHBOARD_NO_DATA
        
    text += TEXT_DASHBOARD_EXPORTS
    return text
#график нормочасы и колво ремонтов
async def generate_mechanics_dynamics_chart(target_branch: str) -> Optional[io.BytesIO]:
    now = datetime.now()
    start_str = (now - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")

    active_mechs = await db.get_active_mechanics_by_branch(target_branch)
    active_names = {mech.get("name", "Неизвестный").split()[0] for mech in active_mechs}
    mech_stats = {name: {"to": 0, "client": 0} for name in active_names}

    raw_data = []
    repairs = await db.get_raw_repairs_for_period(start_str, target_branch)
    
    for doc in repairs:
        mech_name = doc.get("employer_name", "Неизвестно").split()[0] 
        if mech_name not in active_names:
            continue
            
        st = doc.get("start_time", "")
        hours = float(doc.get("sum_norm_time") or 0.0)
        w_type = doc.get("work_type", "")

        if "Техническое" in w_type or "🛠️" in w_type:
            mech_stats[mech_name]["to"] += 1
        elif "Клиентский" in w_type or "🔧" in w_type:
            mech_stats[mech_name]["client"] += 1
        
        dt_str = st.split()[0] if isinstance(st, str) and st else None
        if dt_str:
            raw_data.append({
                "date": dt_str, 
                "mechanic": mech_name, 
                "hours": hours, 
                "bike_count": 1 
            })

    if not raw_data:
        return None

    df_chart = pd.DataFrame(raw_data)

    pivot_hours = df_chart.groupby(["date", "mechanic"])["hours"].sum().unstack(fill_value=0)
    pivot_bikes = df_chart.groupby(["date", "mechanic"])["bike_count"].sum().unstack(fill_value=0)

    top_mechanics = pivot_hours.sum().nlargest(7).index
    pivot_hours = pivot_hours[top_mechanics]
    pivot_bikes = pivot_bikes[top_mechanics]

    legend_labels = []
    for mech in top_mechanics:
        to_cnt = mech_stats[mech]["to"]
        kl_cnt = mech_stats[mech]["client"]
        legend_labels.append(f"{mech} (ТО: {to_cnt} | Кл: {kl_cnt})")
        
    pivot_hours.columns = legend_labels
    pivot_bikes.columns = legend_labels

    plt.style.use("dark_background")
    
    fig, (ax1, ax2) = plt.subplots(nrows=2, ncols=1, figsize=(11, 8.5), dpi=160, sharex=True)
    branch_title = target_branch.upper() if target_branch != "ALL" else "ВСЕ ФИЛИАЛЫ"


    pivot_hours.plot(kind="line", marker="o", ax=ax1, linewidth=1.5, colormap="spring")
    ax1.set_title(f"НОРМО-ЧАСЫ: {branch_title} (За 30 дней)\n", 
                  fontsize=13, color="#FF00FF", fontweight="bold")
    ax1.set_ylabel("Норма-часы", color="#888888", fontsize=11)
    ax1.grid(True, linestyle="--", alpha=0.2)

    ax1.spines['top'].set_visible(False)
    ax1.spines['right'].set_visible(False)
    if ax1.get_legend():
        ax1.get_legend().remove()

    pivot_bikes.plot(kind="line", marker="s", ax=ax2, linewidth=1.5, colormap="spring")
    ax2.set_title("КОЛИЧЕСТВО РЕМОНТОВ (ШТ.)", fontsize=11, color="#00FFCC", fontweight="bold")
    ax2.set_ylabel("Кол-во байков", color="#888888", fontsize=11)
    ax2.set_xlabel("Дата", labelpad=10, color="#888888")
    ax2.grid(True, linestyle="--", alpha=0.2)
    ax2.spines['top'].set_visible(False)
    ax2.spines['right'].set_visible(False)
    
    ax2.legend(title="Мастера (Всего за 30 дней)", facecolor="#111111", 
               edgecolor="#333333", loc="center left", bbox_to_anchor=(1.0, 1.1), fontsize=10)

    plt.xticks(rotation=30)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", facecolor="#0d0d0d")
    buf.seek(0)
    
    plt.close(fig)
    return buf
    