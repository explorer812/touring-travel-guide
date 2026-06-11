import math
import time

import httpx

from app.config import GAODE_API_KEY
from app.utils.cache_manager import cache_manager


class GaodeClient:
    BASE_URL = "https://restapi.amap.com/v3"

    def __init__(self, api_key: str = GAODE_API_KEY, max_retries: int = 3, retry_delay: float = 1.0):
        self.api_key = api_key
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    def _request_sync(self, endpoint: str, params: dict) -> dict:
        params["key"] = self.api_key
        url = f"{self.BASE_URL}/{endpoint}"
        for attempt in range(self.max_retries):
            try:
                with httpx.Client() as client:
                    resp = client.get(url, params=params, timeout=15.0)
                    resp.raise_for_status()
                    data = resp.json()
                    if data.get("status") == "1":
                        return data
                    if attempt < self.max_retries - 1:
                        time.sleep(self.retry_delay * (2 ** attempt))
                        continue
                    return data
            except (httpx.HTTPError, httpx.TimeoutException):
                if attempt == self.max_retries - 1:
                    return {}
                time.sleep(self.retry_delay * (2 ** attempt))
        return {}

    def geocode(self, address: str, city: str = "") -> dict:
        params = {"address": address}
        if city:
            params["city"] = city
        return self._request_sync("geocode/geo", params)

    def get_poi_location(self, poi_name: str, city: str) -> str | None:
        cache_key = f"gaode_poi_loc_{city}_{poi_name}"
        cached = cache_manager.get(cache_key)
        if cached is not None:
            return cached.get("location")

        data = self._request_sync("place/text", {
            "keywords": poi_name,
            "city": city,
            "offset": 1,
        })
        pois = data.get("pois", [])
        if pois:
            location = pois[0].get("location", "")
            cache_manager.set(cache_key, {"location": location})
            return location
        return None

    def get_poi_details(self, poi_name: str, city: str) -> dict | None:
        cache_key = f"gaode_poi_detail_{city}_{poi_name}"
        cached = cache_manager.get(cache_key)
        if cached is not None:
            return cached

        data = self._request_sync("place/text", {
            "keywords": poi_name,
            "city": city,
            "offset": 1,
        })
        pois = data.get("pois", [])
        if not pois:
            return None

        poi = pois[0]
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

        open_time = biz_ext.get("open_time", "") or poi.get("opentime", "")
        if not open_time or open_time in ("[]", "", "暂无"):
            open_time = ""

        opentime2 = biz_ext.get("opentime2", "") or ""
        if not open_time and opentime2:
            open_time = opentime2

        photos = poi.get("photos", [])
        photo_urls = []
        if isinstance(photos, list):
            for p in photos[:3]:
                if isinstance(p, dict) and p.get("url"):
                    photo_urls.append(p["url"])
                elif isinstance(p, str):
                    photo_urls.append(p)

        result = {
            "location": poi.get("location", ""),
            "rating": rating,
            "open_time": open_time,
            "photos": photo_urls,
            "address": poi.get("address", ""),
            "type": poi.get("type", ""),
        }
        cache_manager.set(cache_key, result)
        return result

    def get_driving_duration_minutes(self, origin: str, destination: str) -> float | None:
        cache_key = f"gaode_drive_{origin}_{destination}"
        cached = cache_manager.get(cache_key)
        if cached is not None:
            return cached.get("duration_minutes")

        data = self._request_sync("direction/driving", {
            "origin": origin,
            "destination": destination,
        })
        route = data.get("route", {})
        paths = route.get("paths", [])
        if paths:
            duration_sec = float(paths[0].get("duration", 0))
            duration_min = duration_sec / 60.0
            cache_manager.set(cache_key, {"duration_minutes": round(duration_min, 1)})
            return round(duration_min, 1)
        return None

    def get_walking_duration_minutes(self, origin: str, destination: str) -> float | None:
        cache_key = f"gaode_walk_{origin}_{destination}"
        cached = cache_manager.get(cache_key)
        if cached is not None:
            return cached.get("duration_minutes")

        data = self._request_sync("direction/walking", {
            "origin": origin,
            "destination": destination,
        })
        route = data.get("route", {})
        paths = route.get("paths", [])
        if paths:
            duration_sec = float(paths[0].get("duration", 0))
            distance_m = float(paths[0].get("distance", 0))
            duration_min = duration_sec / 60.0
            cache_manager.set(cache_key, {
                "duration_minutes": round(duration_min, 1),
                "distance_meters": round(distance_m, 0),
            })
            return round(duration_min, 1)
        return None

    def search_poi(self, keywords: str, city: str, offset: int = 20) -> dict:
        return self._request_sync("place/text", {
            "keywords": keywords,
            "city": city,
            "offset": offset,
        })

    def around_search(self, location: str, keywords: str = "", radius: int = 3000,
                      types: str = "", offset: int = 20) -> dict:
        params = {
            "location": location,
            "radius": radius,
            "offset": offset,
        }
        if keywords:
            params["keywords"] = keywords
        if types:
            params["types"] = types
        return self._request_sync("place/around", params)

    def around_search_polygon(self, keywords: str, polygon: str,
                              types: str = "", offset: int = 20) -> dict:
        params = {
            "polygon": polygon,
            "offset": offset,
        }
        if keywords:
            params["keywords"] = keywords
        if types:
            params["types"] = types
        return self._request_sync("place/polygon", params)

    @staticmethod
    def haversine_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        R = 6371000.0
        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlng / 2) ** 2)
        c = 2 * math.asin(math.sqrt(a))
        return R * c

    @staticmethod
    def bearing_deg(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        lat1_r, lat2_r = math.radians(lat1), math.radians(lat2)
        dlng = math.radians(lng2 - lng1)
        x = math.sin(dlng) * math.cos(lat2_r)
        y = (math.cos(lat1_r) * math.sin(lat2_r) -
             math.sin(lat1_r) * math.cos(lat2_r) * math.cos(dlng))
        return (math.degrees(math.atan2(x, y)) + 360) % 360

    @staticmethod
    def destination_point(lat: float, lng: float, bearing_deg: float, distance_m: float) -> tuple[float, float]:
        R = 6371000.0
        lat_r = math.radians(lat)
        lng_r = math.radians(lng)
        bearing_r = math.radians(bearing_deg)
        dist_r = distance_m / R
        dest_lat_r = math.asin(
            math.sin(lat_r) * math.cos(dist_r) +
            math.cos(lat_r) * math.sin(dist_r) * math.cos(bearing_r)
        )
        dest_lng_r = lng_r + math.atan2(
            math.sin(bearing_r) * math.sin(dist_r) * math.cos(lat_r),
            math.cos(dist_r) - math.sin(lat_r) * math.sin(dest_lat_r)
        )
        return math.degrees(dest_lat_r), math.degrees(dest_lng_r)

    @staticmethod
    def build_fan_polygon_points(
        center_lat: float, center_lng: float,
        bearing: float, half_angle: float,
        radius_m: float, num_points: int = 12,
    ) -> list[tuple[float, float]]:
        points = [(center_lat, center_lng)]
        start_angle = bearing - half_angle
        end_angle = bearing + half_angle
        for i in range(num_points + 1):
            angle = start_angle + (end_angle - start_angle) * i / num_points
            lat, lng = GaodeClient.destination_point(center_lat, center_lng, angle, radius_m)
            points.append((lat, lng))
        points.append((center_lat, center_lng))
        return points

    @staticmethod
    def polygon_to_gaode_str(points: list[tuple[float, float]]) -> str:
        parts = []
        for lat, lng in points:
            parts.append(f"{lng},{lat}")
        return "|".join(parts)


gaode_client = GaodeClient()
