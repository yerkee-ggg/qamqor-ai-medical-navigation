import re
import requests
from app import config

ASTANA_CENTER = (71.4304, 51.1282)  # longitude, latitude


class TwoGisService:
    SEARCH_URL = "https://catalog.api.2gis.com/3.0/items"
    ROUTE_URL = "https://routing.api.2gis.com/routing/7.0.0/global"

    def search_medical_places(self, categories=None):
        if not config.DGIS_CATALOG_KEY:
            raise RuntimeError("Медициналық мекемелерді іздеу қызметі уақытша қолжетімсіз.")

        queries = categories or [
            "медицинский центр", "поликлиника", "больница", "клиника",
            "медицинская лаборатория", "диагностический центр", "стоматология",
            "реабилитационный центр", "детская поликлиника", "женская консультация",
            "емхана", "медициналық орталық"
        ]
        found = {}

        for query in queries:
            page = 1
            # Для демонстрационного ключа ограничиваем число запросов.
            while page <= 5:
                params = {
                    "key": config.DGIS_CATALOG_KEY,
                    "q": query,
                    "type": "branch",
                    "point": f"{ASTANA_CENTER[0]},{ASTANA_CENTER[1]}",
                    "radius": 50000,
                    "page": page,
                    "page_size": 10,
                    "locale": "ru_RU",
                    "search_type": "discovery",
                    "fields": "items.point,items.address,items.full_address_name,items.rubrics",
                }
                try:
                    response = requests.get(self.SEARCH_URL, params=params, timeout=30)
                    response.raise_for_status()
                    data = response.json()
                except requests.RequestException as error:
                    raise RuntimeError(f"2GIS каталогынан '{query}' санатын іздеу қатесі: {error}") from error

                meta = data.get("meta", {})
                if meta.get("code") not in (None, 200):
                    message = meta.get("error", {}).get("message", "2GIS API сұранысты қабылдамады.")
                    raise RuntimeError(message)

                result = data.get("result", {})
                items = result.get("items", [])
                for item in items:
                    point = item.get("point") or item.get("geometry", {}).get("centroid")
                    lon = point.get("lon") if isinstance(point, dict) else None
                    lat = point.get("lat") if isinstance(point, dict) else None
                    address = item.get("full_address_name") or item.get("address_name") or ""
                    if not address and isinstance(item.get("address"), dict):
                        address = item["address"].get("name") or item["address"].get("formatted") or ""

                    place_id = str(item.get("id", ""))
                    if not place_id:
                        continue

                    found[place_id] = {
                        "two_gis_id": place_id,
                        "name": item.get("name", "Медициналық мекеме"),
                        "address": address,
                        "lat": lat,
                        "lon": lon,
                        "rubrics": item.get("rubrics", []),
                    }

                total = int(result.get("total", 0) or 0)
                if not items or page * 10 >= total or len(items) < 10:
                    break
                page += 1

        return [place for place in found.values() if place.get("lat") is not None and place.get("lon") is not None]

    @staticmethod
    def _read_linestring(text):
        """2GIS returns LINESTRING(longitude latitude [altitude], ...)."""
        if not text or "(" not in text or ")" not in text:
            return []
        inside = text[text.find("(") + 1:text.rfind(")")]
        points = []
        for part in inside.split(","):
            values = re.findall(r"-?\d+(?:\.\d+)?", part)
            if len(values) >= 2:
                points.append([float(values[0]), float(values[1])])
        return points

    def build_pedestrian_route(self, start_lon, start_lat, end_lon, end_lat):
        if not config.DGIS_ROUTING_KEY:
            raise RuntimeError("Маршрут құру қызметі уақытша қолжетімсіз.")

        body = {
            "points": [
                {"type": "walking", "lon": float(start_lon), "lat": float(start_lat), "start": True},
                {"type": "walking", "lon": float(end_lon), "lat": float(end_lat)},
            ],
            "transport": "walking",
            "filters": ["dirt_road", "ferry", "highway", "ban_stairway"],
            "output": "detailed",
            "locale": "ru",
            "params": {"pedestrian": {"use_instructions": True}},
        }
        try:
            response = requests.post(
                self.ROUTE_URL,
                params={"key": config.DGIS_ROUTING_KEY},
                json=body,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as error:
            raise RuntimeError(f"2GIS маршрут сұранысында қате: {error}") from error

        if data.get("type") == "error" or data.get("status") not in (None, "OK"):
            raise RuntimeError(data.get("message") or "2GIS маршрутты құра алмады. Басқа бастапқы нүктені таңдаңыз.")

        routes = data.get("result") or []
        if not routes:
            raise RuntimeError("2GIS маршрут таппады. Басқа бастапқы нүктені таңдаңыз.")

        route = routes[0]
        coordinates = []
        directions = []

        # Пешеходный ответ содержит начальный и конечный пешие отрезки,
        # а также геометрию каждого шага маршрута.
        for key in ("begin_pedestrian_path",):
            selection = route.get(key, {}).get("geometry", {}).get("selection")
            coordinates.extend(self._read_linestring(selection))

        for maneuver in route.get("maneuvers", []):
            comment = maneuver.get("comment")
            if comment and comment not in ("start", "finish"):
                directions.append(comment)
            path = maneuver.get("outcoming_path", {})
            for geometry in path.get("geometry", []):
                coordinates.extend(self._read_linestring(geometry.get("selection")))

        selection = route.get("end_pedestrian_path", {}).get("geometry", {}).get("selection")
        coordinates.extend(self._read_linestring(selection))

        # Удаляем соседние одинаковые точки.
        clean_coordinates = []
        for point in coordinates:
            if not clean_coordinates or point != clean_coordinates[-1]:
                clean_coordinates.append(point)

        if len(clean_coordinates) < 2:
            raise RuntimeError("2GIS маршрут қайтарды, бірақ картаға арналған сызық координаттары табылмады.")

        return {
            "distance": route.get("total_distance", 0),
            "duration": route.get("total_duration", 0),
            "maneuvers": route.get("maneuvers", []),
            "directions": directions,
            "coordinates": clean_coordinates,
        }
