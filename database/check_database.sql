-- Qamqor AI: тексеру скрипті. qamqor_ai базасында орындаңыз.
SELECT COUNT(*) AS table_count
FROM information_schema.tables
WHERE table_schema = 'public' AND table_type = 'BASE TABLE';

SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
ORDER BY table_name;

SELECT 'Users' AS table_name, COUNT(*) AS row_count FROM "Users"
UNION ALL SELECT 'Patients', COUNT(*) FROM "Patients"
UNION ALL SELECT 'Clinics', COUNT(*) FROM "Clinics"
UNION ALL SELECT 'Doctors', COUNT(*) FROM "Doctors"
UNION ALL SELECT 'DoctorSchedules', COUNT(*) FROM "DoctorSchedules"
UNION ALL SELECT 'Appointments', COUNT(*) FROM "Appointments"
UNION ALL SELECT 'MedicalDocuments', COUNT(*) FROM "MedicalDocuments"
UNION ALL SELECT 'LabResults', COUNT(*) FROM "LabResults"
UNION ALL SELECT 'HealthMetrics', COUNT(*) FROM "HealthMetrics"
UNION ALL SELECT 'MedicalRoutes', COUNT(*) FROM "MedicalRoutes"
ORDER BY table_name;
