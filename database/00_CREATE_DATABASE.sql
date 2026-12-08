-- Run this script in pgAdmin while connected to the default "postgres" database.
-- Run only once. If qamqor_ai already exists, do not run this file again.
CREATE DATABASE qamqor_ai
    WITH OWNER = postgres
    ENCODING = 'UTF8'
    TEMPLATE = template0;
