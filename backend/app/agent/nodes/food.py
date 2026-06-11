import random
import re

from app.agent.state import TravelState
from app.utils.cache_manager import cache_manager
from app.utils.gaode_client import GaodeClient, gaode_client
from app.utils.llm_client import call_llm_json, call_llm_text


MEAL_TYPE_CODES = "050100|050200"

TITLE_GENERATE_PROMPT = """你是一个旅行文案创作专家。请根据我提供的旅行信息，独立创作一个15字以内、极具旅行氛围感的主标题。

创作要求：
1. 标题必须15字以内（含标点）
2. 标题中必须自然融入目的地名称和行程天数信息，但不要生硬拼接，要像诗句一样浑然天成
3. 要突出这趟旅行最独特的气质：是山水自然的诗意、都市探索的活力、历史人文的厚重、还是美食寻味的烟火气
4. 根据目的地气质灵活选择风格——西湖可以是水墨诗意，重庆可以是赛博烟火，大理可以是风花雪月，上海可以是摩登复古
5. 不要出现"攻略""指南""推荐""必去""打卡"等任何功利性词汇
6. 标题要有画面感和情绪感染力，像朋友兴奋地向你说起TA刚结束的旅行

创作方法：
- 不要简单地把目的地和天数拼接在一起（如"杭州3日游"这种太生硬）
- 尝试用意象、氛围、感受来承载信息
- 好的标题让人读完就能想象出那趟旅行的画面

输出格式：只输出标题文本，不要任何额外内容。"""

BUDGET_WEIGHTS = {
    "低": {"rating": 0.2, "price": 0.4, "distance": 0.2, "queue": 0.2},
    "中": {"rating": 0.3, "price": 0.2, "distance": 0.2, "queue": 0.3},
    "高": {"rating": 0.3, "price": 0.1, "distance": 0.2, "queue": 0.4},
}

FOOD_PREF_WEIGHTS = {
    "口味优先": {"rating": 0.4, "price": 0.1, "distance": 0.1, "queue": 0.4},
    "不想排队": {"rating": 0.2, "price": 0.1, "distance": 0.2, "queue": 0.5},
    "距离优先": {"rating": 0.2, "price": 0.1, "distance": 0.5, "queue": 0.2},
}

DEFAULT_WEIGHTS = {"rating": 0.3, "price": 0.2, "distance": 0.2, "queue": 0.3}

DAY_START_HOUR = 9.0

CUISINE_CLASSIFY_PROMPT = """你是一个美食分类专家。请对以下餐厅进行两项判断：

任务1：判断该餐厅是否为正餐餐厅
正餐餐厅定义：提供完整坐席用餐体验的餐厅，顾客可以坐下来点菜、享用一顿正餐（如中餐厅、火锅店、烧烤店、日料店、西餐厅等）。
非正餐餐厅：小吃店、快餐店、奶茶/咖啡/甜品店、面包店、便利店、零食店等，这些店铺不适合作为旅行中的正餐推荐。

任务2：对正餐餐厅进行菜系分类
分类要体现该城市的饮食特色（如武汉应有"楚菜/湖北菜"、西安应有"陕菜"、成都应有"川菜"等）。
通用正餐分类包括：火锅、烧烤、海鲜、面食、日料、西餐、川菜、湘菜、粤菜、东北菜等。
分类粒度适中，建议6-12个类别之间。

输入：目标城市 + 餐厅列表（含名称、类型、地址）
输出：每个餐厅的判断结果

输出格式为严格JSON，不要包含任何Markdown格式标记或额外文本：
{"餐厅名称1": {"is_proper_meal": true, "category": "楚菜"}, "餐厅名称2": {"is_proper_meal": false, "category": "快餐"}, ...}"""

LOCAL_SPECIALTY_PROMPT = """你是一个美食鉴赏专家。你的任务是从一组候选餐厅中筛选出具有当地特色的餐厅。

筛选标准：
1. 餐厅名称或类型应体现当地饮食文化特色（如武汉的热干面/藕汤/武昌鱼、成都的火锅/串串、西安的肉夹馍/泡馍等）
2. 优先选择当地老字号、特色菜馆、地道风味餐厅
3. 排除明显的连锁快餐（如麦当劳、肯德基、华莱士、尊宝比萨等）和与当地特色无关的餐厅
4. 如果餐厅名称中包含当地地名或特色菜名，优先保留

输入：目标城市名称 + 候选餐厅列表（含名称、类型、地址）
输出：筛选后的餐厅名称列表，按当地特色程度降序排列

输出格式为严格JSON，不要包含任何Markdown格式标记或额外文本：
{"selected": ["餐厅名1", "餐厅名2", ...]}"""


def _llm_classify_and_filter(city: str, restaurants: list[dict]) -> tuple[dict[str, str], set[str]]:
    if not restaurants:
        return {}, set()

    cache_key = f"cuisine_classify_{city}"
    cached = cache_manager.get(cache_key)
    if isinstance(cached, dict) and "cuisine_map" in cached:
        return cached["cuisine_map"], set(cached.get("non_meal_names", []))

    restaurant_info = []
    for r in restaurants:
        info = f"名称: {r['name']}"
        if r.get("type"):
            info += f", 类型: {r['type']}"
        if r.get("address"):
            info += f", 地址: {r['address']}"
        restaurant_info.append(info)

    user_prompt = (
        f"目标城市: {city}\n\n"
        f"餐厅列表:\n" +
        "\n".join(f"{i + 1}. {info}" for i, info in enumerate(restaurant_info))
    )

    result = call_llm_json(CUISINE_CLASSIFY_PROMPT, user_prompt)

    cuisine_map = {}
    non_meal_names = set()

    if isinstance(result, dict):
        for name, val in result.items():
            if isinstance(val, dict):
                is_meal = val.get("is_proper_meal", True)
                category = val.get("category", "其他")
                if not is_meal:
                    non_meal_names.add(name)
                else:
                    cuisine_map[name] = category
            else:
                cuisine_map[name] = str(val)

    for r in restaurants:
        name = r["name"]
        if name not in cuisine_map and name not in non_meal_names:
            cuisine_map[name] = "其他"

    cache_manager.set(cache_key, {
        "cuisine_map": cuisine_map,
        "non_meal_names": list(non_meal_names),
    })

    return cuisine_map, non_meal_names


def step1_classify_meal_tags(route_plan: dict) -> dict:
    result = {}
    for day_key, day_data in route_plan.items():
        pois = day_data.get("pois", [])
        cum_times = day_data.get("cumulative_times", [])
        day_tags = {}
        for i, poi in enumerate(pois):
            cum_h = cum_times[i] if i < len(cum_times) else 0.0
            abs_end_h = DAY_START_HOUR + cum_h
            abs_start_h = abs_end_h - poi.get("duration", 2.0)
            tag = _time_to_meal_tag(abs_start_h, abs_end_h)
            day_tags[poi["name"]] = tag
        result[day_key] = day_tags
    return result


def _time_to_meal_tag(start_h: float, end_h: float) -> dict:
    midpoint = (start_h + end_h) / 2.0
    if 9.0 <= midpoint < 11.0:
        return {"tag": "上午加餐", "time_range": (9, 11)}
    elif 11.0 <= midpoint < 15.0:
        return {"tag": "中餐", "time_range": (11, 15)}
    elif 15.0 <= midpoint < 18.0:
        return {"tag": "下午加餐", "time_range": (15, 18)}
    elif midpoint >= 18.0:
        return {"tag": "晚餐", "time_range": (18, 24)}
    else:
        return {"tag": "上午加餐", "time_range": (6, 9)}


def step2_build_fan_search_area(
    poi_lat: float, poi_lng: float,
    next_lat: float | None, next_lng: float | None,
    radius_m: float = 1000.0,
    half_angle: float = 60.0,
) -> list[tuple[float, float]]:
    if next_lat is not None and next_lng is not None:
        bearing = GaodeClient.bearing_deg(poi_lat, poi_lng, next_lat, next_lng)
    else:
        bearing = 0.0

    points = GaodeClient.build_fan_polygon_points(
        poi_lat, poi_lng, bearing, half_angle, radius_m
    )
    return points


def step3_search_restaurants_in_fan(
    center_loc: str,
    next_lat: float | None,
    next_lng: float | None,
    time_range: tuple,
    city: str,
    center_lat: float,
    center_lng: float,
    min_results: int = 5,
) -> list[dict]:
    radius = 1000
    max_radius = 5000
    all_restaurants = []

    while radius <= max_radius:
        if next_lat is not None and next_lng is not None:
            fan_points = step2_build_fan_search_area(
                center_lat, center_lng, next_lat, next_lng, float(radius)
            )
            polygon_str = GaodeClient.polygon_to_gaode_str(fan_points)
            data = gaode_client.around_search_polygon(
                keywords="", polygon=polygon_str, types=MEAL_TYPE_CODES, offset=25
            )
        else:
            data = gaode_client.around_search(
                location=center_loc, radius=radius, types=MEAL_TYPE_CODES, offset=25
            )

        pois = data.get("pois", [])
        for poi in pois:
            restaurant = _parse_restaurant_poi(poi)
            if restaurant:
                all_restaurants.append(restaurant)

        if len(all_restaurants) >= min_results:
            break
        radius += 500

    if not all_restaurants:
        data = gaode_client.around_search(
            location=center_loc, radius=10000, types=MEAL_TYPE_CODES, offset=25
        )
        for poi in data.get("pois", []):
            restaurant = _parse_restaurant_poi(poi)
            if restaurant:
                all_restaurants.append(restaurant)

    if not all_restaurants:
        data = gaode_client.search_poi(
            keywords="餐厅", city=city, offset=20,
        )
        for poi in data.get("pois", []):
            restaurant = _parse_restaurant_poi(poi)
            if restaurant:
                all_restaurants.append(restaurant)

    filtered = []
    for r in all_restaurants:
        open_time = r.get("open_time", "")
        if not open_time or open_time in ("[]", "", "暂无"):
            continue
        if not _check_business_hours(open_time, time_range):
            continue
        filtered.append(r)

    if not filtered:
        filtered = all_restaurants

    seen = set()
    unique = []
    for r in filtered:
        if r["name"] not in seen:
            seen.add(r["name"])
            unique.append(r)

    return unique


def _parse_restaurant_poi(poi: dict) -> dict | None:
    name = poi.get("name", "")
    location = poi.get("location", "")
    if not name or not location:
        return None

    parts = location.split(",")
    if len(parts) != 2:
        return None
    lng, lat = float(parts[0]), float(parts[1])

    biz_ext = poi.get("biz_ext", {})
    if not isinstance(biz_ext, dict):
        biz_ext = {}

    rating_str = biz_ext.get("rating", "") or poi.get("rating", "")
    rating = 0.0
    if rating_str and rating_str not in ("[]", "", "暂无"):
        try:
            rating = float(rating_str)
        except (ValueError, TypeError):
            rating = 0.0

    cost_str = biz_ext.get("cost", "") or poi.get("cost", "")
    avg_price = 0.0
    if cost_str and cost_str not in ("[]", "", "暂无"):
        try:
            avg_price = float(cost_str)
        except (ValueError, TypeError):
            avg_price = 0.0

    open_time = biz_ext.get("open_time", "") or poi.get("opentime", "")
    if not open_time or open_time in ("[]", "", "暂无"):
        open_time = ""

    opentime2 = biz_ext.get("opentime2", "") or ""
    if not open_time and opentime2:
        open_time = opentime2

    type_str = poi.get("type", "")
    tel = poi.get("tel", "")
    address = poi.get("address", "")
    poi_id = poi.get("id", "")
    distance = poi.get("distance", "")
    try:
        dist_m = float(distance) if distance else 0.0
    except (ValueError, TypeError):
        dist_m = 0.0

    photos = poi.get("photos", [])
    photo_urls = []
    if isinstance(photos, list):
        for p in photos[:3]:
            if isinstance(p, dict) and p.get("url"):
                photo_urls.append(p["url"])
            elif isinstance(p, str):
                photo_urls.append(p)

    return {
        "id": poi_id,
        "name": name,
        "lat": lat,
        "lng": lng,
        "location": location,
        "rating": rating,
        "avg_price": avg_price,
        "open_time": open_time,
        "type": type_str,
        "tel": tel,
        "address": address,
        "distance_m": dist_m,
        "photos": photo_urls,
    }


def _check_business_hours(open_time: str, time_range: tuple) -> bool:
    range_start, range_end = time_range

    patterns = [
        r'(\d{1,2}):(\d{2})[~-—](\d{1,2}):(\d{2})',
        r'(\d{1,2}):(\d{2})\s*[-~—]\s*(\d{1,2}):(\d{2})',
        r'(\d{1,2})[:点](\d{0,2})[~-—](\d{1,2})[:点](\d{0,2})',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, open_time)
        if matches:
            for m in matches:
                try:
                    oh_start = int(m[0]) + (int(m[1]) / 60.0 if m[1] else 0)
                    oh_end = int(m[2]) + (int(m[3]) / 60.0 if m[3] else 0)
                except (ValueError, IndexError):
                    continue

                overlap = min(oh_end, float(range_end)) - max(oh_start, float(range_start))
                if overlap <= 0:
                    return False
                coverage = overlap / (range_end - range_start)
                if coverage < 0.5:
                    return False
            return True

    if re.search(r'24|全天|全日', open_time):
        return True

    return False


def _llm_filter_local_specialty(city: str, restaurants: list[dict]) -> list[dict]:
    if not restaurants:
        return restaurants

    restaurant_info = []
    for r in restaurants:
        info = f"名称: {r['name']}"
        if r.get("type"):
            info += f", 类型: {r['type']}"
        if r.get("address"):
            info += f", 地址: {r['address']}"
        restaurant_info.append(info)

    user_prompt = (
        f"目标城市: {city}\n\n"
        f"候选餐厅列表:\n" +
        "\n".join(f"{i + 1}. {info}" for i, info in enumerate(restaurant_info))
    )

    result = call_llm_json(LOCAL_SPECIALTY_PROMPT, user_prompt)

    selected_names = result.get("selected", [])
    if not selected_names:
        return restaurants

    selected_set = set(selected_names)
    prioritized = []
    remaining = []
    for r in restaurants:
        if r["name"] in selected_set:
            prioritized.append(r)
        else:
            remaining.append(r)

    return prioritized + remaining


def step4_score_and_select(
    restaurants: list[dict],
    center_loc: str,
    budget: str,
    food_pref: str,
    used_restaurants: set[str],
    used_cuisines: list[str],
    cuisine_map: dict[str, str],
    top_n: int = 5,
) -> list[dict]:
    if not restaurants:
        return []

    weights = _compute_weights(budget, food_pref)

    for r in restaurants:
        if r.get("distance_m", 0) > 0:
            r["walk_minutes"] = round(r["distance_m"] / 80.0, 1)
        else:
            r["distance_m"] = _compute_distance_m(r["location"], center_loc)
            r["walk_minutes"] = round(r["distance_m"] / 80.0, 1)
        r["queue_probability"] = _estimate_queue_probability(r)
        r["cuisine_category"] = cuisine_map.get(r["name"], "其他")

    max_rating = max((r["rating"] for r in restaurants if r["rating"] > 0), default=5.0)
    max_price = max((r["avg_price"] for r in restaurants if r["avg_price"] > 0), default=200.0)
    max_distance = max((r["distance_m"] for r in restaurants if r["distance_m"] > 0), default=2000.0)

    recent_cuisines = used_cuisines[-5:] if used_cuisines else []

    for r in restaurants:
        norm_rating = r["rating"] / max_rating if max_rating > 0 else 0.5
        norm_price = 1.0 - (r["avg_price"] / max_price) if max_price > 0 and r["avg_price"] > 0 else 0.5
        norm_distance = 1.0 - (r["distance_m"] / max_distance) if max_distance > 0 else 0.5
        norm_queue = 1.0 - r["queue_probability"]

        diversity_penalty = 0.0
        if r["cuisine_category"] in recent_cuisines:
            same_count = recent_cuisines.count(r["cuisine_category"])
            diversity_penalty = same_count * 0.35

        r["score_detail"] = {
            "norm_rating": round(norm_rating, 3),
            "norm_price": round(norm_price, 3),
            "norm_distance": round(norm_distance, 3),
            "norm_queue": round(norm_queue, 3),
            "diversity_penalty": round(diversity_penalty, 3),
        }
        r["final_score"] = round(
            norm_rating * weights["rating"] +
            norm_price * weights["price"] +
            norm_distance * weights["distance"] +
            norm_queue * weights["queue"] -
            diversity_penalty,
            4,
        )

    available = [r for r in restaurants if r["name"] not in used_restaurants]
    available.sort(key=lambda r: r["final_score"], reverse=True)

    return available[:top_n]


def _compute_weights(budget: str, food_pref: str) -> dict:
    bw = BUDGET_WEIGHTS.get(budget, DEFAULT_WEIGHTS)
    fw = FOOD_PREF_WEIGHTS.get(food_pref, DEFAULT_WEIGHTS)

    merged = {}
    for key in DEFAULT_WEIGHTS:
        merged[key] = round(0.5 * bw.get(key, 0.25) + 0.5 * fw.get(key, 0.25), 3)

    total = sum(merged.values())
    if total > 0:
        for key in merged:
            merged[key] = round(merged[key] / total, 3)

    return merged


def _compute_distance_m(restaurant_loc: str, center_loc: str) -> float:
    try:
        r_parts = restaurant_loc.split(",")
        c_parts = center_loc.split(",")
        r_lng, r_lat = float(r_parts[0]), float(r_parts[1])
        c_lng, c_lat = float(c_parts[0]), float(c_parts[1])
        return GaodeClient.haversine_meters(c_lat, c_lng, r_lat, r_lng)
    except (ValueError, IndexError):
        return 9999.0


def _estimate_queue_probability(restaurant: dict) -> float:
    rating = restaurant.get("rating", 0.0)
    price = restaurant.get("avg_price", 0.0)

    if rating >= 4.5 and price <= 80:
        return round(random.uniform(0.6, 0.9), 2)
    elif rating >= 4.0 and price <= 100:
        return round(random.uniform(0.3, 0.6), 2)
    elif rating >= 3.5:
        return round(random.uniform(0.1, 0.4), 2)
    else:
        return round(random.uniform(0.05, 0.2), 2)


def _mock_avg_price() -> float:
    return round(random.uniform(60, 150), 0)


def step5_generate_meituan_deals(
    restaurant_name: str,
    avg_price: float,
    people_count: int,
) -> list[dict]:
    if avg_price <= 0:
        avg_price = _mock_avg_price()

    deals = []
    if people_count <= 1:
        deals.append({
            "title": f"{restaurant_name} 单人超值套餐",
            "price": int(round(avg_price * 0.75, 0)),
            "original_price": int(round(avg_price, 0)),
        })
    else:
        deals.append({
            "title": f"{restaurant_name} {people_count}人欢聚套餐",
            "price": int(round(avg_price * people_count * 0.7, 0)),
            "original_price": int(round(avg_price * people_count, 0)),
        })
        deals.append({
            "title": f"{restaurant_name} {people_count}人招牌套餐",
            "price": int(round(avg_price * people_count * 0.8, 0)),
            "original_price": int(round(avg_price * people_count, 0)),
        })

    return deals


def step6_build_food_plan(
    route_plan: dict,
    meal_tags: dict,
    profile: dict,
    poi_locations: dict,
) -> dict:
    budget = profile.get("budget", "中")
    food_pref = profile.get("food", "距离优先")
    people_count = int(profile.get("people_count", 2))
    destination = profile.get("destination", "未知")

    food_plan = {}
    used_restaurants = set()
    used_cuisines = []
    all_restaurants_by_poi = {}

    for day_key in sorted(route_plan.keys()):
        day_data = route_plan[day_key]
        pois = day_data.get("pois", [])
        day_tags = meal_tags.get(day_key, {})

        for i, poi in enumerate(pois):
            poi_name = poi["name"]
            tag_info = day_tags.get(poi_name, {"tag": "中餐", "time_range": (11, 15)})
            time_range = tag_info["time_range"]

            poi_loc = poi_locations.get(poi_name, "")
            if not poi_loc:
                continue

            poi_lat = poi.get("lat", 0.0)
            poi_lng = poi.get("lng", 0.0)

            next_lat = None
            next_lng = None
            if i + 1 < len(pois):
                next_lat = pois[i + 1].get("lat", 0.0)
                next_lng = pois[i + 1].get("lng", 0.0)

            cache_key = f"food_search_{poi_name}_{tag_info['tag']}"
            cached = cache_manager.get(cache_key)

            if cached is not None:
                restaurants = cached.get("restaurants", [])
            else:
                restaurants = step3_search_restaurants_in_fan(
                    center_loc=poi_loc,
                    next_lat=next_lat,
                    next_lng=next_lng,
                    time_range=time_range,
                    city=destination,
                    center_lat=poi_lat,
                    center_lng=poi_lng,
                )
                cache_manager.set(cache_key, {"restaurants": restaurants})

            all_restaurants_by_poi[poi_name] = restaurants

    all_restaurants_flat = []
    seen_names = set()
    for restaurants in all_restaurants_by_poi.values():
        for r in restaurants:
            if r["name"] not in seen_names:
                seen_names.add(r["name"])
                all_restaurants_flat.append(r)

    cuisine_map, non_meal_names = _llm_classify_and_filter(destination, all_restaurants_flat)

    for poi_name in list(all_restaurants_by_poi.keys()):
        all_restaurants_by_poi[poi_name] = [
            r for r in all_restaurants_by_poi[poi_name]
            if r["name"] not in non_meal_names
        ]

    for poi_name, restaurants in all_restaurants_by_poi.items():
        all_restaurants_by_poi[poi_name] = _llm_filter_local_specialty(destination, restaurants)

    for day_key in sorted(route_plan.keys()):
        day_data = route_plan[day_key]
        pois = day_data.get("pois", [])
        day_tags = meal_tags.get(day_key, {})

        day_food = {}

        for i, poi in enumerate(pois):
            poi_name = poi["name"]
            tag_info = day_tags.get(poi_name, {"tag": "中餐", "time_range": (11, 15)})

            restaurants = all_restaurants_by_poi.get(poi_name, [])

            scored = step4_score_and_select(
                restaurants, poi_locations.get(poi_name, ""), budget, food_pref,
                used_restaurants, used_cuisines, cuisine_map, top_n=5,
            )

            if not scored:
                day_food[poi_name] = {
                    "tag": tag_info["tag"],
                    "recommended": None,
                    "alternatives": [],
                }
                continue

            recommended = scored[0]
            used_restaurants.add(recommended["name"])
            used_cuisines.append(recommended.get("cuisine_category", "其他"))

            rec_price = recommended.get("avg_price", 0)
            if rec_price <= 0:
                rec_price = _mock_avg_price()
                recommended["avg_price"] = rec_price

            meituan_deals = step5_generate_meituan_deals(
                recommended["name"],
                rec_price,
                people_count,
            )

            alternatives = []
            for alt in scored[1:]:
                alt_price = alt.get("avg_price", 0)
                if alt_price <= 0:
                    alt_price = _mock_avg_price()
                    alt["avg_price"] = alt_price

                alt_deals = step5_generate_meituan_deals(
                    alt["name"], alt_price, people_count,
                )
                alternatives.append({
                    "name": alt["name"],
                    "rating": alt["rating"],
                    "avg_price": alt_price,
                    "walk_minutes": alt.get("walk_minutes", 0),
                    "queue_probability": alt["queue_probability"],
                    "final_score": alt["final_score"],
                    "cuisine_category": alt.get("cuisine_category", "其他"),
                    "meituan_deals": alt_deals,
                    "lat": alt["lat"],
                    "lng": alt["lng"],
                    "address": alt.get("address", ""),
                    "open_time": alt.get("open_time", ""),
                })

            queue_label = "低"
            if recommended["queue_probability"] >= 0.6:
                queue_label = "高"
            elif recommended["queue_probability"] >= 0.3:
                queue_label = "中"

            day_food[poi_name] = {
                "tag": tag_info["tag"],
                "recommended": {
                    "name": recommended["name"],
                    "rating": recommended["rating"],
                    "avg_price": rec_price,
                    "walk_minutes": recommended.get("walk_minutes", 0),
                    "queue_probability": recommended["queue_probability"],
                    "queue_label": queue_label,
                    "final_score": recommended["final_score"],
                    "cuisine_category": recommended.get("cuisine_category", "其他"),
                    "meituan_deals": meituan_deals,
                    "lat": recommended["lat"],
                    "lng": recommended["lng"],
                    "address": recommended.get("address", ""),
                    "open_time": recommended.get("open_time", ""),
                },
                "alternatives": alternatives,
            }

        food_plan[day_key] = day_food

    return food_plan


def generate_travel_title(destination: str, route_plan: dict) -> str:
    poi_names = []
    for day_data in route_plan.values():
        for poi in day_data.get("pois", []):
            poi_names.append(poi.get("name", ""))
    poi_list = "、".join(poi_names[:6])
    day_count = len(route_plan)

    user_prompt = f"""目的地：{destination}
行程天数：{day_count}天
行程景点：{poi_list}

请根据以上信息，创作一个15字以内的旅行氛围主标题。发挥你的创意，让标题既有画面感又能让人感受到这趟旅行的独特气质。"""

    try:
        title = call_llm_text(TITLE_GENERATE_PROMPT, user_prompt)
        title = title.strip().strip('"').strip("'").strip("「」").strip()
        if len(title) > 18:
            title = title[:15]
        if not title:
            return f"{destination}的{day_count}天漫行"
        return title
    except Exception:
        return f"{destination}的{day_count}天漫行"


POI_INTRO_PROMPT = """你是一个旅行达人。请为以下景点写一段30字以内的简短介绍，突出它的特色和游玩体验。

要求：
1. 30字以内，简洁有力
2. 突出景点最独特的魅力
3. 像朋友推荐一样自然亲切
4. 不要出现"推荐""攻略"等词汇

输出格式：只输出介绍文本，不要任何额外内容。"""

FOOD_INTRO_PROMPT = """你是一个美食博主。请为以下餐厅写一段30字以内的简短介绍，突出它的招牌菜和用餐体验。

要求：
1. 30字以内，简洁有力
2. 突出餐厅最吸引人的特色
3. 像朋友推荐一样自然亲切
4. 不要出现"推荐""必吃"等词汇

输出格式：只输出介绍文本，不要任何额外内容。"""


def generate_poi_intro(poi_name: str, destination: str) -> str:
    user_prompt = f"目的地：{destination}\n景点：{poi_name}\n请写一段30字以内的简短介绍。"
    try:
        intro = call_llm_text(POI_INTRO_PROMPT, user_prompt)
        intro = intro.strip().strip('"').strip("'")
        if len(intro) > 40:
            intro = intro[:38] + "…"
        return intro or f"{poi_name}是{destination}的知名景点，风景优美，值得一游。"
    except Exception:
        return f"{poi_name}是{destination}的知名景点，风景优美，值得一游。"


def generate_food_intro(food_name: str, destination: str, cuisine: str = "") -> str:
    cuisine_hint = f"，主打{cuisine}" if cuisine else ""
    user_prompt = f"目的地：{destination}\n餐厅：{food_name}{cuisine_hint}\n请写一段30字以内的简短介绍。"
    try:
        intro = call_llm_text(FOOD_INTRO_PROMPT, user_prompt)
        intro = intro.strip().strip('"').strip("'")
        if len(intro) > 40:
            intro = intro[:38] + "…"
        return intro or f"{food_name}是{destination}的人气餐厅{cuisine_hint}，口味地道，环境舒适。"
    except Exception:
        return f"{food_name}是{destination}的人气餐厅{cuisine_hint}，口味地道，环境舒适。"


def step7_build_itinerary(
    route_plan: dict,
    food_plan: dict,
    destination: str = "",
) -> dict:
    itinerary = {}

    for day_key in sorted(route_plan.keys()):
        day_data = route_plan[day_key]
        pois = day_data.get("pois", [])
        day_food = food_plan.get(day_key, {})

        items = []
        transports = []

        for i, poi in enumerate(pois):
            poi_intro = generate_poi_intro(poi["name"], destination) if destination else ""
            items.append({
                "type": "poi",
                "name": poi["name"],
                "lat": poi.get("lat", 0.0),
                "lng": poi.get("lng", 0.0),
                "duration": poi.get("duration", 2.0),
                "open_time": poi.get("open_time", ""),
                "rating": poi.get("rating", 0),
                "photos": poi.get("photos", []),
                "address": poi.get("address", ""),
                "intro": poi_intro,
            })

            food_data = day_food.get(poi["name"], {})
            rec = food_data.get("recommended")

            if rec:
                food_intro = generate_food_intro(rec["name"], destination, rec.get("cuisine_category", "")) if destination else ""
                items.append({
                    "type": "food",
                    "name": rec["name"],
                    "lat": rec.get("lat", 0.0),
                    "lng": rec.get("lng", 0.0),
                    "tag": food_data.get("tag", ""),
                    "rating": rec.get("rating", 0),
                    "avg_price": rec.get("avg_price", 0),
                    "walk_minutes": rec.get("walk_minutes", 0),
                    "queue_label": rec.get("queue_label", "低"),
                    "queue_probability": rec.get("queue_probability", 0),
                    "cuisine_category": rec.get("cuisine_category", ""),
                    "meituan_deals": rec.get("meituan_deals", []),
                    "address": rec.get("address", ""),
                    "open_time": rec.get("open_time", ""),
                    "intro": food_intro,
                })

        for j in range(len(items) - 1):
            curr = items[j]
            nxt = items[j + 1]

            curr_loc = f"{curr['lng']},{curr['lat']}"
            nxt_loc = f"{nxt['lng']},{nxt['lat']}"

            if curr["type"] == "poi" and nxt["type"] == "food":
                mode = "walking"
                dist_m = GaodeClient.haversine_meters(curr["lat"], curr["lng"], nxt["lat"], nxt["lng"])
                duration_min = round(dist_m / 80.0, 1)

                walk_result = gaode_client.get_walking_duration_minutes(curr_loc, nxt_loc)
                if walk_result is not None:
                    duration_min = walk_result
                    walk_cache = cache_manager.get(f"gaode_walk_{curr_loc}_{nxt_loc}")
                    dist_m = walk_cache.get("distance_meters", dist_m) if walk_cache else dist_m

            elif curr["type"] == "food" and nxt["type"] == "poi":
                mode = "driving"
                drive_min = gaode_client.get_driving_duration_minutes(curr_loc, nxt_loc)
                if drive_min is not None:
                    duration_min = drive_min
                    dist_m = 0
                else:
                    dist_m = GaodeClient.haversine_meters(curr["lat"], curr["lng"], nxt["lat"], nxt["lng"])
                    duration_min = round(dist_m / 500.0, 1)

            elif curr["type"] == "poi" and nxt["type"] == "poi":
                mode = "driving"
                drive_min = gaode_client.get_driving_duration_minutes(curr_loc, nxt_loc)
                if drive_min is not None:
                    duration_min = drive_min
                    dist_m = 0
                else:
                    dist_m = GaodeClient.haversine_meters(curr["lat"], curr["lng"], nxt["lat"], nxt["lng"])
                    duration_min = round(dist_m / 500.0, 1)

            else:
                mode = "walking"
                dist_m = GaodeClient.haversine_meters(curr["lat"], curr["lng"], nxt["lat"], nxt["lng"])
                duration_min = round(dist_m / 80.0, 1)

            transport_entry = {
                "from": curr["name"],
                "from_type": curr["type"],
                "to": nxt["name"],
                "to_type": nxt["type"],
                "mode": mode,
                "duration_min": duration_min,
                "distance_m": round(dist_m, 0) if dist_m else 0,
            }

            if mode == "walking" and dist_m > 0:
                transport_entry["display"] = f"步行{duration_min}分钟·{int(round(dist_m))}米"
            elif mode == "driving" and duration_min > 0:
                if dist_m > 0:
                    if dist_m >= 1000:
                        transport_entry["display"] = f"驾车{duration_min}分钟·{round(dist_m / 1000, 1)}公里"
                    else:
                        transport_entry["display"] = f"驾车{duration_min}分钟·{int(round(dist_m))}米"
                else:
                    transport_entry["display"] = f"驾车{duration_min}分钟"
            else:
                transport_entry["display"] = ""

            transports.append(transport_entry)

        itinerary[day_key] = {
            "items": items,
            "transports": transports,
        }

    return itinerary


def recommend_food(state: TravelState) -> dict:
    route_plan = state.route_plan
    profile = state.user_profile
    poi_locations = state.poi_locations

    meal_tags = step1_classify_meal_tags(route_plan)

    food_plan = step6_build_food_plan(route_plan, meal_tags, profile, poi_locations)

    destination = profile.get("destination", "未知")
    travel_title = generate_travel_title(destination, route_plan)

    itinerary = step7_build_itinerary(route_plan, food_plan, destination)

    total_recs = 0
    total_alts = 0
    for day_data in food_plan.values():
        for poi_data in day_data.values():
            if poi_data.get("recommended"):
                total_recs += 1
            total_alts += len(poi_data.get("alternatives", []))

    return {
        "food_plan": food_plan,
        "itinerary": itinerary,
        "travel_title": travel_title,
        "planning_log": [
            f"时间段标签判断完成",
            f"扇形区域搜索+正餐类型筛选+营业时间过滤完成",
            f"LLM非正餐剔除+菜系动态分类完成（适配{profile.get('destination', '未知')}本地饮食文化）",
            f"LLM当地特色餐厅筛选完成",
            f"个性化加权评分+同质去重完成（预算={profile.get('budget', '中')}, 偏好={profile.get('food', '距离优先')}）",
            f"美团套餐模拟完成",
            f"美食推荐完成: 推荐{total_recs}家, 备选{total_alts}家",
            f"LLM生成旅行标题：{travel_title}",
            f"行程合并完成，美食已穿插进路线规划",
        ],
    }
