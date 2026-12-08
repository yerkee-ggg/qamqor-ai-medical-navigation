from app.db import DB


class ClinicRepository:
    def list_clinics(self, search=""):
        sql = '''SELECT id, name, city, address, phone, two_gis_id, latitude, longitude
                 FROM "Clinics"
                 WHERE (%s = '' OR name ILIKE %s OR address ILIKE %s)
                 ORDER BY name'''
        word = f"%{search}%"
        return DB.fetch_all(sql, (search, word, word))

    def save_2gis_place(self, place):
        if not place.get("name") or not place.get("two_gis_id"):
            return None
        return DB.execute(
            '''INSERT INTO "Clinics"
               (name, city, address, two_gis_id, latitude, longitude, description)
               VALUES (%s, 'Астана', %s, %s, %s, %s, '2GIS каталогынан алынған мекеме')
               ON CONFLICT (two_gis_id) DO UPDATE SET
               name = EXCLUDED.name, address = EXCLUDED.address,
               latitude = EXCLUDED.latitude, longitude = EXCLUDED.longitude''',
            (place["name"], place.get("address", ""), place["two_gis_id"],
             place.get("lat"), place.get("lon"))
        )


class DoctorRepository:
    def list_doctors(self, specialization="", city=""):
        sql = '''SELECT d.id, d.full_name, d.specialization, d.experience_years,
                        d.phone, d.biography, d.consultation_price, d.language,
                        c.id AS clinic_id, c.name AS clinic_name, c.city, c.address
                 FROM "Doctors" d
                 LEFT JOIN "Clinics" c ON c.id = d.clinic_id
                 WHERE (%s = '' OR d.specialization ILIKE %s)
                   AND (%s = '' OR COALESCE(c.city, '') ILIKE %s)
                 ORDER BY d.full_name'''
        return DB.fetch_all(sql, (specialization, f"%{specialization}%", city, f"%{city}%"))


class PatientRepository:
    def list_patients(self, search=""):
        word = f"%{search}%"
        return DB.fetch_all(
            """SELECT id, user_id, full_name, birth_date, gender, phone, address
               FROM "Patients" WHERE (%s = '' OR full_name ILIKE %s)
               ORDER BY full_name""",
            (search, word)
        )

    def get_for_user(self, user_id):
        if not user_id:
            return None
        return DB.fetch_one(
            'SELECT id, user_id, full_name, birth_date, gender, phone, address FROM "Patients" WHERE user_id = %s LIMIT 1',
            (user_id,)
        )

    def add_patient(self, full_name, phone, birth_date=None, gender=None, address=""):
        return DB.execute(
            """INSERT INTO "Patients" (full_name, phone, birth_date, gender, address)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (full_name, phone, birth_date, gender, address), returning=True
        )

    def update_patient(self, patient_id, full_name, phone, birth_date=None, gender=None, address=""):
        return DB.execute(
            """UPDATE "Patients" SET full_name = %s, phone = %s, birth_date = %s,
               gender = %s, address = %s WHERE id = %s""",
            (full_name, phone, birth_date, gender, address, patient_id)
        )

    def delete_patient(self, patient_id):
        return DB.execute('DELETE FROM "Patients" WHERE id = %s', (patient_id,))


class AppointmentRepository:
    def list_available_slots(self, doctor_id, day):
        rows = DB.fetch_all(
            """SELECT TO_CHAR(s.slot_at AT TIME ZONE 'Asia/Almaty', 'HH24:MI') AS slot_time
               FROM \"DoctorSchedules\" s
               WHERE s.doctor_id = %s
                 AND (s.slot_at AT TIME ZONE 'Asia/Almaty')::date = %s
                 AND s.is_available = TRUE
                 AND NOT EXISTS (
                     SELECT 1 FROM \"Appointments\" a
                     WHERE a.doctor_id = s.doctor_id
                       AND a.appointment_at = s.slot_at
                       AND a.status <> 'cancelled'
                 )
               ORDER BY s.slot_at""",
            (doctor_id, day)
        )
        return [row["slot_time"] for row in rows if row.get("slot_time")]

    def list_booked_slots(self, doctor_id, day):
        rows = DB.fetch_all(
            """SELECT appointment_at::time AS slot_time
               FROM "Appointments"
               WHERE doctor_id = %s AND appointment_at::date = %s
                 AND status <> 'cancelled'""",
            (doctor_id, day)
        )
        return {row["slot_time"].strftime("%H:%M") for row in rows if row.get("slot_time")}

    def list_upcoming(self, limit=10, patient_id=None):
        sql = """SELECT a.id, a.appointment_at, a.status, a.reason,
                        p.full_name AS patient_name, d.full_name AS doctor_name,
                        d.specialization, c.name AS clinic_name, c.address
                 FROM "Appointments" a
                 JOIN "Patients" p ON p.id = a.patient_id
                 JOIN "Doctors" d ON d.id = a.doctor_id
                 JOIN "Clinics" c ON c.id = a.clinic_id
                 WHERE a.appointment_at >= CURRENT_TIMESTAMP
                   AND a.status <> 'cancelled'"""
        params = []
        if patient_id:
            sql += " AND a.patient_id = %s"
            params.append(patient_id)
        sql += " ORDER BY a.appointment_at LIMIT %s"
        params.append(limit)
        return DB.fetch_all(sql, tuple(params))

    def create(self, patient_id, doctor_id, clinic_id, appointment_at, reason=""):
        return DB.execute(
            '''INSERT INTO "Appointments"
               (patient_id, doctor_id, clinic_id, appointment_at, status, reason)
               VALUES (%s, %s, %s, %s, 'scheduled', %s) RETURNING id''',
            (patient_id, doctor_id, clinic_id, appointment_at, reason), returning=True
        )


class DocumentRepository:
    def add_document(self, patient_id, title, doc_type, file_path, mime_type, document_date=None, extracted_text=""):
        return DB.execute(
            '''INSERT INTO "MedicalDocuments"
               (patient_id, title, document_type, file_path, mime_type, document_date, extracted_text)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id''',
            (patient_id, title, doc_type, file_path, mime_type, document_date, extracted_text), returning=True
        )

    def list_documents(self, patient_id=None):
        if patient_id:
            return DB.fetch_all('''SELECT * FROM "MedicalDocuments"
                                   WHERE patient_id = %s ORDER BY uploaded_at DESC''', (patient_id,))
        return DB.fetch_all('''SELECT * FROM "MedicalDocuments" ORDER BY uploaded_at DESC LIMIT 30''')


class LabRepository:
    def add_result(self, patient_id, test_name, result_value, unit="", reference_range="", tested_at=None):
        return DB.execute(
            '''INSERT INTO "LabResults"
               (patient_id, test_name, result_value, result_numeric, unit, reference_range, tested_at, status)
               VALUES (%s, %s, %s, %s, %s, %s, COALESCE(%s, CURRENT_TIMESTAMP), 'ready')
               RETURNING id''',
            (patient_id, test_name, str(result_value), float(str(result_value).replace(',', '.')), unit, reference_range, tested_at), returning=True
        )

    def list_results(self, patient_id=None):
        if patient_id:
            return DB.fetch_all('''SELECT * FROM "LabResults"
                                   WHERE patient_id = %s ORDER BY tested_at DESC NULLS LAST''', (patient_id,))
        return DB.fetch_all('''SELECT * FROM "LabResults" ORDER BY tested_at DESC NULLS LAST LIMIT 50''')


class AIHistoryRepository:
    def add(self, patient_id, document_id, analysis_type, input_summary, result_text, model_name="", user_id=None):
        return DB.execute(
            '''INSERT INTO "AIAnalysisHistory"
               (user_id, patient_id, document_id, analysis_type, input_summary, result_text, model_name)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id''',
            (user_id, patient_id, document_id, analysis_type, input_summary, result_text, model_name), returning=True
        )


class RouteRepository:
    def list_routes(self, patient_id=None):
        if patient_id:
            return DB.fetch_all('''SELECT * FROM "MedicalRoutes"
                                   WHERE patient_id = %s ORDER BY created_at DESC''', (patient_id,))
        return DB.fetch_all('''SELECT * FROM "MedicalRoutes" ORDER BY created_at DESC LIMIT 20''')

    def add_step(self, route_id, number, title, description="", clinic_id=None, planned_at=None):
        return DB.execute(
            '''INSERT INTO "MedicalRouteSteps"
               (medical_route_id, step_number, title, description, clinic_id, planned_at)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id''',
            (route_id, number, title, description, clinic_id, planned_at), returning=True
        )


class ComparisonRepository:
    def save_session(self, title, rows, weights, directions, results, user_id=None):
        session = DB.execute(
            '''INSERT INTO "ClinicComparisonSessions" (user_id, title, status)
               VALUES (%s, %s, 'completed') RETURNING id''',
            (user_id, title), returning=True
        )
        if not session:
            return None
        session_id = session["id"]
        clinic_ids = {}
        for row in rows:
            clinic_id = row.get("clinic_id")
            if not clinic_id:
                saved = DB.execute(
                    '''INSERT INTO "Clinics" (name, city, address, description)
                       VALUES (%s, 'Астана', %s, 'Пайдаланушы салыстыру үшін енгізген мекеме')
                       RETURNING id''',
                    (row["name"], row.get("address") or "Мекенжай көрсетілмеген"), returning=True
                )
                clinic_id = saved["id"] if saved else None
            if not clinic_id:
                continue
            clinic_ids[row["name"]] = clinic_id
            for code, weight in weights.items():
                label = {
                    "distance": "Қашықтық", "price": "Баға",
                    "rating": "Рейтинг", "access": "Қолжетімділік"
                }.get(code, code)
                direction = directions.get(code, "max")
                criteria = DB.execute(
                    '''INSERT INTO "DecisionCriteria" (code, name, preferred_direction, default_weight)
                       VALUES (%s, %s, %s, %s)
                       ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name
                       RETURNING id''',
                    (code, label, direction, weight), returning=True
                )
                if criteria:
                    value = row.get(code)
                    DB.execute(
                        '''INSERT INTO "ClinicComparisonValues"
                           (session_id, clinic_id, criterion_id, value_numeric)
                           VALUES (%s, %s, %s, %s)
                           ON CONFLICT (session_id, clinic_id, criterion_id) DO UPDATE
                           SET value_numeric = EXCLUDED.value_numeric''',
                        (session_id, clinic_id, criteria["id"], value)
                    )
        for rank, result in enumerate(results, start=1):
            clinic_id = clinic_ids.get(result["name"])
            if clinic_id:
                DB.execute(
                    '''INSERT INTO "ClinicComparisonResults"
                       (session_id, clinic_id, final_score, rank_position, explanation)
                       VALUES (%s, %s, %s, %s, %s)
                       ON CONFLICT (session_id, clinic_id) DO UPDATE SET
                       final_score = EXCLUDED.final_score, rank_position = EXCLUDED.rank_position,
                       explanation = EXCLUDED.explanation''',
                    (session_id, clinic_id, result["score"], rank, ", ".join(result.get("details", [])))
                )
        return session_id
