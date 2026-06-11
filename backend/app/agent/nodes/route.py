

from app.agent.state import RHYTHM_MAX_HOURS, STYLE_WEIGHTS, TravelState
from app.utils.cache_manager import cache_manager
from app.utils.gaode_client import gaode_client
from app.utils.llm_client import call_llm_json


STEP1_SYSTEM_PROMPT = """你是一个旅行数据分析专家。你的任务是统计景点在旅行笔记中被提及的频数。

输入：一组旅行笔记内容
输出：统计每个景点在多少篇不同的笔记中被提及

严格要求：
1. 仔细阅读每篇笔记，识别其中提到的所有景点名称
2. 同一篇笔记中同一景点多次提及只计1次
3. 景点名称要使用标准名称，不要添加多余修饰词
4. 只统计真正的景点/景区，不包括餐厅、酒店、商场等
5. 绝对不要将城市名、省份名、地区名作为景点统计（如"武汉"、"北京"、"四川"等都不是景点）
6. 景点必须是具体的游览地点（如"黄鹤楼"、"东湖"、"武汉大学"等）

输出格式为严格JSON，不要包含任何Markdown格式标记或额外文本：
{"景点名称1": 频数, "景点名称2": 频数, ...}"""


STEP2_SYSTEM_PROMPT = """你是一个旅行规划专家。你的任务是判断景点是否通常适合白天游玩。

输入：一组热门景点名称
输出：判断每个景点是否通常在白天游玩

判断规则：
- 标记为1：该景点通常在白天游玩（如自然风光、主题乐园、博物馆、古迹等）
- 标记为0：该景点通常在夜间游玩或全天候皆可但以夜间为主（如夜市、酒吧街、灯光秀等）

输出格式为严格JSON，不要包含任何Markdown格式标记或额外文本：
{"景点名称1": 1, "景点名称2": 0, ...}"""


STEP3_SYSTEM_PROMPT = """你是一个旅行时间估算专家。你的任务是估算每个景点的建议游玩时长。

输入：一组景点名称
输出：估算每个景点的建议游玩时长（单位：小时）

估算规则：
1. 基于景点类型、面积、常见游玩项目综合判断
2. 大型景区（如国家公园、主题乐园）通常3-5小时
3. 中型景点（如寺庙、博物馆、公园）通常1.5-3小时
4. 小型景点（如观景台、地标打卡点）通常0.5-1.5小时
5. 时长保留1位小数

输出格式为严格JSON，不要包含任何Markdown格式标记或额外文本：
{"景点名称1": 预估时长, "景点名称2": 预估时长, ...}"""


STEP4_SYSTEM_PROMPT = """你是一个旅行路线分析专家。你的任务是统计景点之间的转移频数。

输入：一组旅行笔记内容和一个热门景点列表
输出：统计每对景点之间的转移频数

统计规则：
1. 在每篇笔记中，如果按游玩顺序先后提到了景点A和景点B（A在B之前），则记录一次从A到B的转移
2. 同一篇笔记中同一转移方向只计1次
3. 转移具有方向性：A→B和B→A是不同的转移
4. 只统计列表中包含的景点之间的转移
5. 如果某景点没有向其他景点的转移记录，则不需要为它创建条目

输出格式为严格JSON，不要包含任何Markdown格式标记或额外文本：
{"出发景点1": {"转移景点A": 频数, "转移景点B": 频数}, "出发景点2": {"转移景点C": 频数}, ...}"""


def _format_notes_for_prompt(notes: list) -> str:
    parts = []
    for note in notes:
        if isinstance(note, dict):
            nid = note.get("id", "?")
            content = note.get("content", "")
            parts.append(f"笔记{nid}: {content}")
        else:
            parts.append(str(note))
    return "\n\n".join(parts)


_CITY_NAMES = {
    "武汉", "北京", "上海", "成都", "重庆", "杭州", "西安", "厦门",
    "丽江", "大理", "长沙", "青岛", "桂林", "张家界", "三亚",
    "广州", "深圳", "南京", "苏州", "昆明", "拉萨", "哈尔滨",
    "大连", "珠海", "洛阳", "敦煌", "天津", "郑州", "济南",
    "福州", "合肥", "南昌", "贵阳", "太原", "石家庄", "沈阳",
    "长春", "呼和浩特", "南宁", "海口", "兰州", "银川", "西宁",
    "乌鲁木齐", "拉萨", "台北", "香港", "澳门",
    "四川", "湖北", "湖南", "广东", "浙江", "江苏", "山东",
    "河南", "河北", "福建", "安徽", "江西", "贵州", "云南",
    "陕西", "甘肃", "青海", "宁夏", "新疆", "西藏", "广西",
    "海南", "辽宁", "吉林", "黑龙江", "内蒙古", "山西",
}


def step1_poi_frequency(destination: str, notes: list) -> dict:
    cache_key = f"poi_freq_{destination}"
    cached = cache_manager.get(cache_key)
    if cached is not None:
        return cached

    notes_text = _format_notes_for_prompt(notes)
    user_prompt = f"请统计以下旅行笔记中各景点的被提及频数：\n\n{notes_text}"
    result = call_llm_json(STEP1_SYSTEM_PROMPT, user_prompt)

    filtered = {}
    for name, freq in result.items():
        if name in _CITY_NAMES:
            continue
        if len(name) <= 1:
            continue
        filtered[name] = freq

    cache_manager.set(cache_key, filtered)
    return filtered


def step2_daytime_judgment(destination: str, all_pois: list[str]) -> dict:
    uncached = []
    result = {}
    for poi in all_pois:
        cache_key = f"poi_daytime_{poi}"
        cached = cache_manager.get(cache_key)
        if cached is not None:
            result[poi] = cached.get("is_daytime", 1)
        else:
            uncached.append(poi)

    if uncached:
        poi_list = "、".join(uncached)
        user_prompt = f"请判断以下景点是否通常适合白天游玩：{poi_list}"
        llm_result = call_llm_json(STEP2_SYSTEM_PROMPT, user_prompt)

        for poi in uncached:
            val = llm_result.get(poi, 1)
            result[poi] = val
            cache_manager.set(f"poi_daytime_{poi}", {"is_daytime": val})

    return result


def step3_estimate_duration(destination: str, all_pois: list[str]) -> dict:
    uncached = []
    result = {}
    for poi in all_pois:
        cache_key = f"poi_duration_{poi}"
        cached = cache_manager.get(cache_key)
        if cached is not None:
            result[poi] = cached.get("duration", 2.0)
        else:
            uncached.append(poi)

    if uncached:
        poi_list = "、".join(uncached)
        user_prompt = f"请估算以下景点的建议游玩时长（小时）：{poi_list}"
        llm_result = call_llm_json(STEP3_SYSTEM_PROMPT, user_prompt)

        for poi in uncached:
            val = llm_result.get(poi, 2.0)
            result[poi] = val
            cache_manager.set(f"poi_duration_{poi}", {"duration": val})

    return result


def step4_transfer_matrix(destination: str, notes: list, all_pois: list[str]) -> dict:
    cache_key = f"transfer_matrix_{destination}_all"
    cached = cache_manager.get(cache_key)
    if cached is not None:
        return cached

    notes_text = _format_notes_for_prompt(notes)
    poi_list = "、".join(all_pois)
    user_prompt = (
        f"热门景点列表：{poi_list}\n\n"
        f"请根据以下旅行笔记，统计上述景点之间的转移频数：\n\n{notes_text}"
    )
    result = call_llm_json(STEP4_SYSTEM_PROMPT, user_prompt)

    cache_manager.set(cache_key, result)
    return result


def _resolve_poi_locations(poi_names: list[str], city: str) -> dict:
    locations = {}
    for poi in poi_names:
        loc = gaode_client.get_poi_location(poi, city)
        if loc:
            locations[poi] = loc
    return locations


def _resolve_poi_details(poi_names: list[str], city: str) -> dict:
    details = {}
    for poi in poi_names:
        detail = gaode_client.get_poi_details(poi, city)
        if detail:
            details[poi] = detail
    return details


def _get_driving_minutes(origin_loc: str, dest_loc: str) -> float:
    result = gaode_client.get_driving_duration_minutes(origin_loc, dest_loc)
    if result is not None:
        return result
    return 999.0


def _compute_hot_index(route_pois: list[str], poi_frequencies: dict) -> float:
    route_freq_sum = sum(poi_frequencies.get(poi, 0) for poi in route_pois)
    total_freq_sum = sum(poi_frequencies.values()) if poi_frequencies else 1
    if total_freq_sum == 0:
        return 0.0
    return route_freq_sum / total_freq_sum


def _compute_transport_score(total_transport_min: float, max_transport_min: float) -> float:
    if max_transport_min <= 0:
        return 1.0
    return 1.0 - (total_transport_min / max_transport_min)


def _try_append_nighttime_poi(
    current_poi: str,
    current_time: float,
    max_hours: float,
    nighttime_pois: set[str],
    visited: set[str],
    poi_duration_map: dict,
    transfer_matrix: dict,
    poi_locations: dict,
    route: list[str],
    cumulative_times: list[float],
    transport_segments: list[dict],
    total_transport_min: float,
) -> tuple[bool, float]:
    candidates = transfer_matrix.get(current_poi, {})
    night_candidates = {
        poi: freq for poi, freq in candidates.items()
        if poi in nighttime_pois and poi not in visited and poi in poi_locations
    }
    if not night_candidates:
        return False, total_transport_min

    sorted_night = sorted(night_candidates.items(), key=lambda x: x[1], reverse=True)

    for night_poi, freq in sorted_night:
        origin_loc = poi_locations[current_poi]
        dest_loc = poi_locations[night_poi]
        drive_min = _get_driving_minutes(origin_loc, dest_loc)

        if drive_min > 45.0:
            continue

        drive_hours = drive_min / 60.0
        night_duration = poi_duration_map.get(night_poi, 1.5)
        new_cumulative = current_time + drive_hours + night_duration

        if new_cumulative > max_hours:
            continue

        route.append(night_poi)
        transport_segments.append({
            "from": current_poi,
            "to": night_poi,
            "driving_minutes": drive_min,
        })
        cumulative_times.append(round(new_cumulative, 2))
        visited.add(night_poi)
        return True, total_transport_min + drive_min

    return False, total_transport_min


def _greedy_route_from_start(
    start_poi: str,
    daytime_pois: set[str],
    nighttime_pois: set[str],
    poi_duration_map: dict,
    transfer_matrix: dict,
    poi_locations: dict,
    poi_frequencies: dict,
    max_hours: float,
    used_pois: set[str],
) -> dict:
    route = [start_poi]
    cumulative_times = [poi_duration_map.get(start_poi, 2.0)]
    transport_segments = []
    total_transport_min = 0.0
    current_poi = start_poi
    current_time = poi_duration_map.get(start_poi, 2.0)
    visited = {start_poi} | used_pois

    while current_time < max_hours:
        transfer_candidates = transfer_matrix.get(current_poi, {})
        sorted_transfer = sorted(transfer_candidates.items(), key=lambda x: x[1], reverse=True)

        added = False

        for next_poi, freq in sorted_transfer:
            if next_poi in visited:
                continue
            if next_poi not in daytime_pois:
                continue
            if next_poi not in poi_locations or current_poi not in poi_locations:
                continue

            origin_loc = poi_locations[current_poi]
            dest_loc = poi_locations[next_poi]
            drive_min = _get_driving_minutes(origin_loc, dest_loc)

            if drive_min > 45.0:
                continue

            drive_hours = drive_min / 60.0
            next_duration = poi_duration_map.get(next_poi, 2.0)
            new_cumulative = current_time + drive_hours + next_duration

            route.append(next_poi)
            transport_segments.append({
                "from": current_poi,
                "to": next_poi,
                "driving_minutes": drive_min,
            })
            total_transport_min += drive_min
            cumulative_times.append(round(new_cumulative, 2))
            visited.add(next_poi)
            current_poi = next_poi
            current_time = new_cumulative
            added = True
            break

        if not added:
            fallback_pois = sorted(
                [p for p in daytime_pois if p not in visited and p in poi_locations],
                key=lambda p: poi_frequencies.get(p, 0),
                reverse=True,
            )
            for next_poi in fallback_pois:
                origin_loc = poi_locations[current_poi]
                dest_loc = poi_locations[next_poi]
                drive_min = _get_driving_minutes(origin_loc, dest_loc)

                if drive_min > 45.0:
                    continue

                drive_hours = drive_min / 60.0
                next_duration = poi_duration_map.get(next_poi, 2.0)
                new_cumulative = current_time + drive_hours + next_duration

                route.append(next_poi)
                transport_segments.append({
                    "from": current_poi,
                    "to": next_poi,
                    "driving_minutes": drive_min,
                })
                total_transport_min += drive_min
                cumulative_times.append(round(new_cumulative, 2))
                visited.add(next_poi)
                current_poi = next_poi
                current_time = new_cumulative
                added = True
                break

        if not added:
            break

    if current_time < max_hours and nighttime_pois:
        appended, total_transport_min = _try_append_nighttime_poi(
            current_poi, current_time, max_hours, nighttime_pois, visited,
            poi_duration_map, transfer_matrix, poi_locations,
            route, cumulative_times, transport_segments, total_transport_min,
        )

        if not appended and current_time < max_hours:
            appended, total_transport_min = _try_append_nighttime_poi(
                current_poi, current_time, max_hours, nighttime_pois, visited,
                poi_duration_map, {}, poi_locations,
                route, cumulative_times, transport_segments, total_transport_min,
            )

    return {
        "pois": route,
        "cumulative_times": cumulative_times,
        "transport_segments": transport_segments,
        "total_transport_min": round(total_transport_min, 1),
    }


def step5_generate_all_routes(
    daytime_pois: set[str],
    nighttime_pois: set[str],
    poi_duration_map: dict,
    transfer_matrix: dict,
    poi_locations: dict,
    poi_frequencies: dict,
    max_hours: float,
    used_pois: set[str],
) -> list[dict]:
    all_routes = []
    for start in daytime_pois:
        if start in used_pois:
            continue
        if start not in poi_locations:
            continue
        route_data = _greedy_route_from_start(
            start, daytime_pois, nighttime_pois, poi_duration_map,
            transfer_matrix, poi_locations, poi_frequencies, max_hours, used_pois,
        )
        if len(route_data["pois"]) >= 2:
            all_routes.append(route_data)
    return all_routes


def step6_score_and_rank(
    all_routes: list[dict],
    poi_frequencies: dict,
    style: str,
) -> list[dict]:
    if not all_routes:
        return []

    weights = STYLE_WEIGHTS.get(style, STYLE_WEIGHTS["便捷交通"])
    hot_weight = weights["hot"]
    transport_weight = weights["transport"]

    max_transport = max(r["total_transport_min"] for r in all_routes) if all_routes else 1.0
    if max_transport <= 0:
        max_transport = 1.0

    scored = []
    for route in all_routes:
        hot_index = _compute_hot_index(route["pois"], poi_frequencies)
        transport_score = _compute_transport_score(route["total_transport_min"], max_transport)
        final_score = hot_index * hot_weight + transport_score * transport_weight
        route["hot_index"] = round(hot_index, 4)
        route["transport_score"] = round(transport_score, 4)
        route["final_score"] = round(final_score, 4)
        scored.append(route)

    scored.sort(key=lambda r: r["final_score"], reverse=True)
    return scored


def step7_build_multi_day_plan(
    daytime_pois: set[str],
    nighttime_pois: set[str],
    poi_duration_map: dict,
    transfer_matrix: dict,
    poi_locations: dict,
    poi_frequencies: dict,
    max_hours: float,
    style: str,
    num_days: int,
) -> tuple[dict, list[dict]]:
    best_plan = {}
    used_pois = set()

    for day_num in range(1, num_days + 1):
        all_routes = step5_generate_all_routes(
            daytime_pois, nighttime_pois, poi_duration_map,
            transfer_matrix, poi_locations, poi_frequencies, max_hours, used_pois,
        )
        ranked = step6_score_and_rank(all_routes, poi_frequencies, style)

        if not ranked:
            best_plan[f"day{day_num}"] = {
                "pois": [],
                "cumulative_times": [],
                "transport_segments": [],
                "total_transport_min": 0,
                "hot_index": 0.0,
                "final_score": 0.0,
            }
            continue

        best = ranked[0]
        best_plan[f"day{day_num}"] = best
        used_pois.update(best["pois"])

    alternative_plans = _build_alternative_plans(
        daytime_pois, nighttime_pois, poi_duration_map,
        transfer_matrix, poi_locations, poi_frequencies, max_hours, style, num_days,
    )

    return best_plan, alternative_plans


def _build_alternative_plans(
    daytime_pois: set[str],
    nighttime_pois: set[str],
    poi_duration_map: dict,
    transfer_matrix: dict,
    poi_locations: dict,
    poi_frequencies: dict,
    max_hours: float,
    style: str,
    num_days: int,
) -> list[dict]:
    alt_plans = []
    for alt_rank in [1, 2]:
        alt_plan = {}
        used_pois = set()

        for day_num in range(1, num_days + 1):
            all_routes = step5_generate_all_routes(
                daytime_pois, nighttime_pois, poi_duration_map,
                transfer_matrix, poi_locations, poi_frequencies, max_hours, used_pois,
            )
            ranked = step6_score_and_rank(all_routes, poi_frequencies, style)

            if not ranked:
                alt_plan[f"day{day_num}"] = {
                    "pois": [],
                    "cumulative_times": [],
                    "transport_segments": [],
                    "total_transport_min": 0,
                    "hot_index": 0.0,
                    "final_score": 0.0,
                }
                continue

            pick_idx = min(alt_rank, len(ranked) - 1)
            chosen = ranked[pick_idx]
            alt_plan[f"day{day_num}"] = chosen
            used_pois.update(chosen["pois"])

        if any(day["pois"] for day in alt_plan.values()):
            alt_plans.append(alt_plan)

    return alt_plans


def _enrich_route_plan_with_details(
    route_plan: dict,
    poi_locations: dict,
    poi_duration_map: dict,
    poi_details: dict,
) -> dict:
    enriched = {}
    for day_key, day_data in route_plan.items():
        pois = day_data.get("pois", [])
        enriched_pois = []
        for poi_name in pois:
            loc = poi_locations.get(poi_name, "")
            lat, lng = 0.0, 0.0
            if loc and "," in loc:
                parts = loc.split(",")
                lng = float(parts[0])
                lat = float(parts[1])
            detail = poi_details.get(poi_name, {})
            enriched_pois.append({
                "name": poi_name,
                "duration": poi_duration_map.get(poi_name, 2.0),
                "lat": lat,
                "lng": lng,
                "open_time": detail.get("open_time", ""),
                "rating": detail.get("rating", 0),
                "photos": detail.get("photos", []),
                "address": detail.get("address", ""),
            })

        transport_info = []
        for seg in day_data.get("transport_segments", []):
            drive_min = seg["driving_minutes"]
            drive_str = f"驾车{int(drive_min)}分钟" if drive_min < 60 else f"驾车{drive_min / 60:.1f}小时"
            transport_info.append({
                "from": seg["from"],
                "to": seg["to"],
                "mode": "驾车",
                "duration": drive_str,
                "driving_minutes": drive_min,
            })

        enriched[day_key] = {
            "pois": enriched_pois,
            "cumulative_times": day_data.get("cumulative_times", []),
            "transport_info": transport_info,
            "hot_index": day_data.get("hot_index", 0.0),
            "final_score": day_data.get("final_score", 0.0),
            "total_transport_min": day_data.get("total_transport_min", 0),
        }
    return enriched


def generate_routes(state: TravelState) -> dict:
    profile = state.user_profile
    destination = profile.get("destination", "未知")
    notes = state.raw_notes
    rhythm = profile.get("rhythm", "正常")
    style = profile.get("style", "便捷交通")
    days = int(profile.get("days", 1))
    max_hours = RHYTHM_MAX_HOURS.get(rhythm, 8.0)

    poi_frequencies = step1_poi_frequency(destination, notes)

    all_pois = list(poi_frequencies.keys())

    poi_daytime_map = step2_daytime_judgment(destination, all_pois)
    poi_duration_map = step3_estimate_duration(destination, all_pois)
    transfer_matrix = step4_transfer_matrix(destination, notes, all_pois)

    daytime_pois = set(poi for poi in all_pois if poi_daytime_map.get(poi, 1) == 1)
    nighttime_pois = set(poi for poi in all_pois if poi_daytime_map.get(poi, 1) == 0)

    poi_locations = _resolve_poi_locations(all_pois, destination)
    poi_details = _resolve_poi_details(all_pois, destination)

    route_plan_raw, alternative_plans_raw = step7_build_multi_day_plan(
        daytime_pois=daytime_pois,
        nighttime_pois=nighttime_pois,
        poi_duration_map=poi_duration_map,
        transfer_matrix=transfer_matrix,
        poi_locations=poi_locations,
        poi_frequencies=poi_frequencies,
        max_hours=max_hours,
        style=style,
        num_days=days,
    )

    route_plan = _enrich_route_plan_with_details(route_plan_raw, poi_locations, poi_duration_map, poi_details)
    alternative_plans = [
        _enrich_route_plan_with_details(alt, poi_locations, poi_duration_map, poi_details)
        for alt in alternative_plans_raw
    ]

    action = "confirm"

    if action == "regenerate" and alternative_plans:
        route_plan = alternative_plans.pop(0)

    return {
        "poi_frequencies": poi_frequencies,
        "poi_daytime_map": poi_daytime_map,
        "poi_duration_map": poi_duration_map,
        "transfer_matrix": transfer_matrix,
        "poi_locations": poi_locations,
        "route_plan": route_plan,
        "alternative_plans": alternative_plans,
        "planning_log": [
            f"景点频数统计完成，共{len(poi_frequencies)}个景点",
            f"白天/夜间判断完成，白天{len(daytime_pois)}个，夜间{len(nighttime_pois)}个",
            f"游玩时长估算完成",
            f"转移频数矩阵构建完成（全量{len(all_pois)}景点）",
            f"贪心路线生成完成，节奏={rhythm}({max_hours}h)，风格={style}，夜间景点可追加至末尾",
            f"加权得分排序完成，权重: hot={STYLE_WEIGHTS[style]['hot']}, transport={STYLE_WEIGHTS[style]['transport']}",
            f"{days}天路线规划完成，备选方案{len(alternative_plans)}套",
        ],
    }
