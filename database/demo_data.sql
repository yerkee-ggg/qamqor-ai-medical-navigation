-- Qamqor AI: тексеруге арналған үлгілік деректер.
-- Бұл нақты клиника немесе нақты дәрігерлер туралы ақпарат емес.
-- database/schema.sql файлын орындағаннан кейін ғана іске қосыңыз.

BEGIN;

-- Үлгілік клиника
INSERT INTO "Clinics" (name, city, address, phone, description)
SELECT
    'Qamqor оқу клиникасы (үлгі)',
    'Астана',
    'Астана қаласы, үлгілік мекенжай',
    '+7 700 000 00 00',
    'Тек бағдарламаны тексеруге арналған демонстрациялық клиника'
WHERE NOT EXISTS (
    SELECT 1 FROM "Clinics"
    WHERE name = 'Qamqor оқу клиникасы (үлгі)' AND city = 'Астана'
);

-- Үлгілік дәрігерлер
INSERT INTO "Doctors" (clinic_id, full_name, specialization, experience_years, consultation_price, language, biography)
SELECT c.id, v.full_name, v.specialization, v.experience_years, v.price, v.language, 'Демонстрациялық дерек. Нақты дәрігер емес.'
FROM "Clinics" c
CROSS JOIN (VALUES
    ('Айдана Сәрсенова (үлгі)', 'Кардиолог', 18, 12000, 'Қазақша, орысша'),
    ('Ерлан Әбішев (үлгі)', 'Терапевт', 15, 10000, 'Қазақша, орысша'),
    ('Мадина Төлегенова (үлгі)', 'Невролог', 12, 11000, 'Қазақша')
) AS v(full_name, specialization, experience_years, price, language)
WHERE c.name = 'Qamqor оқу клиникасы (үлгі)'
  AND NOT EXISTS (
      SELECT 1 FROM "Doctors" d
      WHERE d.clinic_id = c.id AND d.full_name = v.full_name
  );

-- Үлгілік пациент
INSERT INTO "Patients" (full_name, birth_date, gender, phone, address)
SELECT 'Әлия Омарова (үлгі)', DATE '2000-01-01', 'female', '+7 700 000 00 01', 'Астана (үлгі мекенжай)'
WHERE NOT EXISTS (
    SELECT 1 FROM "Patients" WHERE full_name = 'Әлия Омарова (үлгі)'
);

-- Келесі үш күнге сынақ қабылдау уақыттары
INSERT INTO "DoctorSchedules" (doctor_id, slot_at, duration_minutes, is_available)
SELECT d.id, ((CURRENT_DATE + days.day_no) + times.slot_time) AT TIME ZONE 'Asia/Almaty', 30, TRUE
FROM "Doctors" d
CROSS JOIN (VALUES (1), (2), (3)) AS days(day_no)
CROSS JOIN (VALUES (TIME '09:00'), (TIME '10:30'), (TIME '11:00'), (TIME '14:00')) AS times(slot_time)
WHERE d.full_name IN (
    'Айдана Сәрсенова (үлгі)',
    'Ерлан Әбішев (үлгі)',
    'Мадина Төлегенова (үлгі)'
)
ON CONFLICT (doctor_id, slot_at) DO NOTHING;

-- Бір үлгілік қабылдау жеке кабинетте көрінуі үшін
INSERT INTO "Appointments" (patient_id, doctor_id, clinic_id, appointment_at, status, reason)
SELECT p.id, d.id, c.id,
       ((CURRENT_DATE + 1) + TIME '10:30') AT TIME ZONE 'Asia/Almaty',
       'confirmed', 'Бағдарламаны тексеруге арналған үлгілік қабылдау'
FROM "Patients" p
JOIN "Clinics" c ON c.name = 'Qamqor оқу клиникасы (үлгі)'
JOIN "Doctors" d ON d.clinic_id = c.id AND d.full_name = 'Айдана Сәрсенова (үлгі)'
WHERE p.full_name = 'Әлия Омарова (үлгі)'
  AND NOT EXISTS (
      SELECT 1 FROM "Appointments" a
      WHERE a.doctor_id = d.id
        AND a.appointment_at = ((CURRENT_DATE + 1) + TIME '10:30') AT TIME ZONE 'Asia/Almaty'
        AND a.status <> 'cancelled'
  );

-- Талдаулар динамикасына арналған үш үлгілік гемоглобин нәтижесі
INSERT INTO "LabResults"
    (patient_id, clinic_id, test_name, result_value, result_numeric, unit, reference_range, status, tested_at)
SELECT p.id, c.id, 'Гемоглобин', v.result_value, v.result_numeric, 'г/л', 'Зертхананың референстік аралығы', 'ready',
       ((CURRENT_DATE - v.days_ago) + TIME '09:00') AT TIME ZONE 'Asia/Almaty'
FROM "Patients" p
JOIN "Clinics" c ON c.name = 'Qamqor оқу клиникасы (үлгі)'
CROSS JOIN (VALUES
    (60, '115', 115.0),
    (30, '125', 125.0),
    (1, '120', 120.0)
) AS v(days_ago, result_value, result_numeric)
WHERE p.full_name = 'Әлия Омарова (үлгі)'
  AND NOT EXISTS (
      SELECT 1 FROM "LabResults" lr
      WHERE lr.patient_id = p.id
        AND lr.test_name = 'Гемоглобин'
        AND lr.tested_at = ((CURRENT_DATE - v.days_ago) + TIME '09:00') AT TIME ZONE 'Asia/Almaty'
  );

-- Бір үлгілік медициналық маршрут
INSERT INTO "MedicalRoutes" (patient_id, doctor_id, title, description, status, planned_end_date)
SELECT p.id, d.id, 'Бастапқы тексеру маршруты (үлгі)',
       'Бағдарламаның маршрут бетін тексеруге арналған үлгілік маршрут.',
       'in_progress', CURRENT_DATE + 14
FROM "Patients" p
JOIN "Clinics" c ON c.name = 'Qamqor оқу клиникасы (үлгі)'
JOIN "Doctors" d ON d.clinic_id = c.id AND d.full_name = 'Айдана Сәрсенова (үлгі)'
WHERE p.full_name = 'Әлия Омарова (үлгі)'
  AND NOT EXISTS (
      SELECT 1 FROM "MedicalRoutes" r
      WHERE r.patient_id = p.id AND r.title = 'Бастапқы тексеру маршруты (үлгі)'
  );

INSERT INTO "MedicalRouteSteps" (medical_route_id, step_number, title, description, clinic_id, status)
SELECT r.id, v.step_number, v.title, v.description, c.id, v.status
FROM "MedicalRoutes" r
JOIN "Patients" p ON p.id = r.patient_id
JOIN "Clinics" c ON c.name = 'Qamqor оқу клиникасы (үлгі)'
CROSS JOIN (VALUES
    (1, 'Дәрігер қабылдауы', 'Бастапқы консультация (үлгі)', 'completed'),
    (2, 'Қан талдауын тапсыру', 'Зертханалық талдау нәтижесін тіркеу (үлгі)', 'completed'),
    (3, 'Қайта қабылдау', 'Нәтижелерді дәрігермен талқылау (үлгі)', 'pending')
) AS v(step_number, title, description, status)
WHERE p.full_name = 'Әлия Омарова (үлгі)'
  AND r.title = 'Бастапқы тексеру маршруты (үлгі)'
  AND NOT EXISTS (
      SELECT 1 FROM "MedicalRouteSteps" s
      WHERE s.medical_route_id = r.id AND s.step_number = v.step_number
  );

COMMIT;

-- Тексеру: үлгілік клиника, дәрігерлер және пациент.
SELECT id, name, city, address
FROM "Clinics"
WHERE name = 'Qamqor оқу клиникасы (үлгі)';

SELECT id, full_name, specialization
FROM "Doctors"
WHERE full_name LIKE '%(үлгі)';

SELECT id, full_name, phone
FROM "Patients"
WHERE full_name = 'Әлия Омарова (үлгі)';
