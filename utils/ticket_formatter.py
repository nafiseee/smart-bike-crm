from typing import Dict, Any, List
from texts import * 
from utils.deduplication.norm_hours import get_smart_kpi_total, USE_SMART_KPI

# генерация наряда
def format_ticket_text(data: Dict[str, Any], highlight_works: List[str] = None) -> str:
    
    if highlight_works is None:
        highlight_works = []

    gid = data.get('global_id', TEXT_TICKET_ID_PENDING)
    master = data.get('employer_name', TEXT_MASTER_UNKNOWN).split()[0]
    date = str(data.get('start_time', ''))
    if len(date) >= 16:
        date = date[:16]

    s = TEXT_TICKET_HEADER.format(gid=gid)
    s += f"👨‍🔧 {master} • {date}\n\n"

    client_lines = []
    if data.get('full_name'):
        client_lines.append(f"{TEXT_TICKET_CLIENT_PREFIX} {data['full_name']}")
    if data.get('phone_number'):
        client_lines.append(f"{TEXT_TICKET_PHONE_PREFIX} {data['phone_number']}")
    if data.get('act_id') and data.get('act_id') not in ["0", "Акт отсутствует"]:
        client_lines.append(f"{TEXT_TICKET_ACT_PREFIX} {data['act_id']}")

    bike_str = f"{data.get('b_model', '')} {data.get('b_id', '')}".strip()
    if bike_str:
        client_lines.append(f"{TEXT_TICKET_BIKE_PREFIX} {bike_str}")
        
    if data.get('iot_id'):
        client_lines.append(f"{TEXT_TICKET_IOT_PREFIX} {data['iot_id']}")
        
    if data.get('akb_id'):
        capacity = data.get('capacity', '—')
        client_lines.append(f"{TEXT_TICKET_AKB_PREFIX} {data['akb_id']} {TEXT_TICKET_CAPACITY_PREFIX} {capacity})")

    if client_lines:
        s += TEXT_TICKET_INPUTS_TITLE
        for i, line in enumerate(client_lines):
            char = "└" if i == len(client_lines) - 1 else "├"
            s += f"{char} {line}\n"
        s += "\n"

    s += TEXT_TICKET_WORKS_TITLE
    
    order_lines = data.get("order_lines", [])
    raw_total_time = 0.0

    if not order_lines:
        s += TEXT_TICKET_WORKS_EMPTY
    else:
        works_count = data.get("works_count", {})
        for line in order_lines:
            work_name = line.get("work_name", TEXT_WORK_UNKNOWN)
            n_time = float(line.get("norm_time", 0.0))
            spares = line.get("attached_spares", [])
            raw_total_time += n_time

            count = works_count.get(work_name, 1)
            work_disp = work_name if count == 1 else f"{work_name} ({count}x)"
            
            # Подсветка новых работ
            if work_name in highlight_works:
                s += f"▫️ <b>{work_disp}</b> ⚡️\n"
            else:
                s += f"▫️ {work_disp}\n"

            for i, spare in enumerate(spares):
                char = "└" if i == len(spares) - 1 else "├"
                s += f"     {char} ⚙️ <i>{spare}</i>\n"

    if raw_total_time == 0 and data.get("norm_time"):
        raw_total_time = sum(float(t) for t in data["norm_time"])

    comment = data.get("comment")
    if comment:
        s += f"\n💬 <b>Комментарий:</b>\n<i>— {comment}</i>\n"
        s += f"💡 <i>Свайпни, чтобы переписать, или отправь «-» для удаления</i>\n"
    else:
        s += f"\n💡 <i>Свайпни по этому сообщению, чтобы добавить коммент</i>\n"

    # 🧠 ВНЕДРЕНИЕ SHADOW MODE ДЛЯ SMART KPI
    if USE_SMART_KPI and order_lines:
        kpi_data = get_smart_kpi_total(order_lines)
        smart_total = kpi_data["total"]
        savings = kpi_data["savings"]
        
        if smart_total < raw_total_time:
            # Считаем, какой процент "воздуха" мы убрали
            fraud_pct = round((savings / raw_total_time) * 100)
            s += f"\n📊 <b>Норма-часы: <s>{round(raw_total_time, 1)}</s>  {smart_total} ч.</b>"
        else:
            s += f"\n📊 <b>Норма-часы: {round(raw_total_time, 1)}</b>"
    else:
        s += TEXT_TICKET_TOTAL_HOURS.format(hours=round(raw_total_time, 1))

    return s