import json
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QFrame, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QDoubleSpinBox
)
from app import config
from app.db import DB
from app.repositories import ClinicRepository
from app.services.dgis_service import TwoGisService
from app.ui.widgets import Worker, card, page_heading, muted_label, green_button

try:
    from PySide6.QtWebEngineWidgets import QWebEngineView
except ImportError:
    QWebEngineView = None


class MapPage(QWidget):
    def __init__(self):
        super().__init__()
        self.service = TwoGisService()
        self.clinic_repo = ClinicRepository()
        self.places = []
        self.selected_place = None
        self._worker = None

        root = QVBoxLayout(self)
        root.setContentsMargins(34, 24, 34, 28)
        root.setSpacing(14)
        root.addWidget(page_heading("Клиникалар картасы", "Астанадағы медициналық мекемелер картасы",
                                    "Астанадағы емханалар, ауруханалар және зертханаларды картадан табыңыз."))

        filters, filters_l = card()
        row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Мысалы: кардиология, зертхана, емхана...")
        self.category = QLineEdit()
        self.category.setPlaceholderText("Санат (міндетті емес)")
        self.search_button = green_button("Медициналық мекемелерді іздеу", True)
        self.search_button.clicked.connect(self.search_places)
        self.browser_button = QPushButton("2GIS-те ашу ↗")
        self.browser_button.setObjectName("OutlineButton")
        self.browser_button.clicked.connect(self.open_2gis)
        row.addWidget(self.search, 2)
        row.addWidget(self.category, 1)
        row.addWidget(self.search_button)
        row.addWidget(self.browser_button)
        filters_l.addLayout(row)
        root.addWidget(filters)

        body = QHBoxLayout()
        body.setSpacing(14)
        left, left_l = card("Медициналық мекемелер")
        self.count_label = muted_label("Іздеу әлі орындалған жоқ.")
        left_l.addWidget(self.count_label)
        self.place_list = QListWidget()
        self.place_list.currentRowChanged.connect(self.select_place)
        left_l.addWidget(self.place_list, 1)
        save_btn = green_button("Таңдалған мекемені базаға сақтау")
        save_btn.clicked.connect(self.save_selected)
        left_l.addWidget(save_btn)
        body.addWidget(left, 1)

        right = QVBoxLayout()
        map_card, map_l = card("2GIS картасы")
        self.map_view = None
        if QWebEngineView:
            self.map_view = QWebEngineView()
            self.map_view.setMinimumHeight(440)
            self.map_view.setHtml(self.make_map_html())
            map_l.addWidget(self.map_view)
        else:
            info = QLabel("Карта қазір қолжетімсіз. Медициналық мекемелерді іздеу үшін тізімді пайдаланыңыз.")
            info.setAlignment(Qt.AlignmentFlag.AlignCenter)
            info.setMinimumHeight(440)
            info.setStyleSheet("background:#EAF4EF; border-radius:12px; padding:30px;")
            map_l.addWidget(info)
        right.addWidget(map_card, 1)

        route, route_l = card("2GIS арқылы жаяу маршрут")
        route_row = QHBoxLayout()
        self.start_lon = QDoubleSpinBox(); self.start_lon.setRange(-180, 180); self.start_lon.setDecimals(6); self.start_lon.setValue(71.4304)
        self.start_lat = QDoubleSpinBox(); self.start_lat.setRange(-90, 90); self.start_lat.setDecimals(6); self.start_lat.setValue(51.1282)
        route_row.addWidget(QLabel("Бастапқы бойлық")); route_row.addWidget(self.start_lon)
        route_row.addWidget(QLabel("Ендік")); route_row.addWidget(self.start_lat)
        self.route_button = green_button("Маршрут құру")
        self.route_button.clicked.connect(self.build_route)
        route_row.addWidget(self.route_button)
        route_l.addLayout(route_row)
        self.route_result = muted_label("Маршрутты құру үшін тізімнен медициналық мекемені таңдаңыз.")
        route_l.addWidget(self.route_result)
        right.addWidget(route)
        body.addLayout(right, 2)
        root.addLayout(body, 1)

    def make_map_html(self):
        key = config.DGIS_MAP_KEY
        if not key:
            return """<!DOCTYPE html><html lang='kk'><head><meta charset='utf-8'><style>html,body{margin:0;width:100%;height:100%;background:#EAF4EF;color:#30443B;font-family:Segoe UI,Arial}body{display:flex;align-items:center;justify-content:center;text-align:center}.notice{padding:28px;max-width:420px}h2{font-size:22px}p{color:#66786F}</style></head><body><div class='notice'><h2>Карта уақытша қолжетімсіз</h2><p>Мекемелер тізімінен қажетті орынды таңдап, оның мекенжайын қарай аласыз.</p></div></body></html>"""
        key_json = json.dumps(key)
        return f"""<!DOCTYPE html><html><head><meta charset='utf-8'>
        <meta name='viewport' content='width=device-width, initial-scale=1'>
        <style>html,body,#map{{width:100%;height:100%;margin:0;padding:0;font-family:Arial}}</style>
        <script src='https://mapgl.2gis.com/api/js/v1'></script>
        </head><body><div id='map'></div><script>
        let map, markers=[], routeLine=null;
        const mapKey={key_json};
        function initMap(){{
          if(!window.mapgl) return;
          map=new mapgl.Map('map',{{key:mapKey,center:[71.4304,51.1282],zoom:11}});
          window.addClinicMarkers=function(items){{
            markers.forEach(m=>m.destroy()); markers=[];
            items.forEach(p=>{{
              if(p.lon !== null && p.lat !== null) markers.push(new mapgl.Marker(map,{{coordinates:[p.lon,p.lat]}}));
            }});
          }};
          window.focusClinic=function(lon,lat){{ if(map) map.setCenter([lon,lat]); map.setZoom(16); }};
          window.drawRoute=function(coords){{
            if(!map || !coords || coords.length < 2) return;
            if(routeLine) routeLine.destroy();
            routeLine=new mapgl.Polyline(map,{{coordinates:coords,width:6,color:'#0B817A'}});
          }};
          window.mapReady=true;
          if(window.pendingClinics) window.addClinicMarkers(window.pendingClinics);
          if(window.pendingRoute) window.drawRoute(window.pendingRoute);
        }}
        const waitMap=setInterval(()=>{{if(window.mapgl){{clearInterval(waitMap);initMap();}}}},250);
        </script></body></html>"""

    def search_places(self):
        if not config.DGIS_CATALOG_KEY:
            QMessageBox.information(self, "Қызмет уақытша қолжетімсіз", "Медициналық мекемелерді іздеу қызметі қазір қолжетімсіз. Кейінірек қайталап көріңіз.")
            self.open_2gis()
            return
        text = self.search.text().strip()
        category = self.category.text().strip()
        queries = [category] if category else None
        if text:
            queries = [text]
        self.search_button.setEnabled(False)
        self.count_label.setText("2GIS каталогынан ізделіп жатыр...")
        self._worker = Worker(self.service.search_medical_places, queries)
        self._worker.done.connect(self.search_done)
        self._worker.failed.connect(self.search_error)
        self._worker.start()

    def search_done(self, places):
        self.search_button.setEnabled(True)
        self.places = places
        self.place_list.clear()
        for place in places:
            item = QListWidgetItem(f"{place['name']}\n{place.get('address', '')}")
            item.setData(Qt.ItemDataRole.UserRole, place)
            self.place_list.addItem(item)
        self.count_label.setText(f"{len(places)} медициналық мекеме табылды")
        if self.map_view and self.map_view.page():
            data = json.dumps(places, ensure_ascii=False)
            self.map_view.page().runJavaScript(f"window.pendingClinics={data}; if(window.mapReady) window.addClinicMarkers(window.pendingClinics);")

    def search_error(self, error):
        self.search_button.setEnabled(True)
        self.count_label.setText("Іздеу орындалмады.")
        QMessageBox.warning(self, "2GIS қатесі", error)

    def select_place(self, row):
        if row < 0 or row >= self.place_list.count():
            return
        self.selected_place = self.place_list.item(row).data(Qt.ItemDataRole.UserRole)
        p = self.selected_place
        self.route_result.setText(f"Таңдалды: {p['name']}\n{p.get('address', '')}")
        if self.map_view and self.map_view.page() and p.get("lon") and p.get("lat"):
            self.map_view.page().runJavaScript(f"if(window.mapReady) window.focusClinic({p['lon']},{p['lat']});")

    def save_selected(self):
        if not self.selected_place:
            QMessageBox.information(self, "Мекеме таңдалмады", "Алдымен тізімнен медициналық мекемені таңдаңыз.")
            return
        if not DB.is_ready():
            QMessageBox.information(self, "Сақтау мүмкін болмады", "Қазір мекемені сақтау мүмкін емес. Кейінірек қайталап көріңіз.")
            return
        saved = self.clinic_repo.save_2gis_place(self.selected_place)
        if saved is None:
            QMessageBox.warning(self, "Сақтау қатесі", DB.last_error or "Мекемені сақтау орындалмады.")
            return
        QMessageBox.information(self, "Сақталды", "Медициналық мекеме таңдаулыларға қосылды.")

    def build_route(self):
        if not self.selected_place:
            QMessageBox.information(self, "Мекеме таңдалмады", "Маршрут құру үшін картадан мекемені таңдаңыз.")
            return
        p = self.selected_place
        self.route_button.setEnabled(False)
        self.route_result.setText("Маршрут есептеліп жатыр...")
        self._worker = Worker(self.service.build_pedestrian_route,
                              self.start_lon.value(), self.start_lat.value(), p["lon"], p["lat"])
        self._worker.done.connect(self.route_done)
        self._worker.failed.connect(self.route_error)
        self._worker.start()

    def route_done(self, data):
        self.route_button.setEnabled(True)
        distance = data.get("distance", 0)
        duration = data.get("duration", 0)
        self.route_result.setText(f"Маршрут дайын. Қашықтық: {distance / 1000:.1f} км · Уақыт: {duration // 60} минут")
        directions = data.get("directions", [])
        if directions:
            self.route_result.setText(
                f"Маршрут дайын. Қашықтық: {distance / 1000:.1f} км · Уақыт: {duration // 60} минут\n"
                + "\n".join(f"{i + 1}. {step}" for i, step in enumerate(directions[:8]))
            )
        if self.map_view and self.map_view.page():
            coordinates = data.get("coordinates", [])
            script = "window.pendingRoute=" + json.dumps(coordinates) + "; if(window.mapReady) window.drawRoute(window.pendingRoute);"
            self.map_view.page().runJavaScript(script)

    def route_error(self, error):
        self.route_button.setEnabled(True)
        self.route_result.setText("Маршрут құру мүмкін болмады.")
        QMessageBox.warning(self, "2GIS маршрут қатесі", error)

    def open_2gis(self):
        query = self.search.text().strip() or "медициналық мекемелер"
        QDesktopServices.openUrl(QUrl("https://2gis.kz/astana/search/" + requests_quote(query)))


def requests_quote(text):
    from urllib.parse import quote
    return quote(text)
