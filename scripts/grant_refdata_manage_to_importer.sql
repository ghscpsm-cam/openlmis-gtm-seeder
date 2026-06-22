\echo === Grant rights de gestion de datos maestros a data_importer ===
-- Inserta asignaciones globales (sin facility/program) en referencedata.right_assignments,
-- que es la tabla que OpenLMIS consulta para autorizar. Idempotente. Mismo patrón que el
-- grant_lots_manage_to_importer.sql del openlmis-importer.
-- Solo se insertan rights que existan en referencedata.rights (el JOIN los filtra).
--
-- ALCANCE ACTUAL: solo los rights de los datos del set mínimo (Programs, FacilityTypes,
-- GeographicLevels/Zones, Facilities). Para sembrar más entidades (orderables, supervisory
-- nodes, supply lines, reasons, etc.) agregar sus rights al bloque `wanted`.
-- NOTA: rights de usuarios/roles/cuentas de servicio (USERS_MANAGE, USER_ROLES_MANAGE,
-- SERVICE_ACCOUNTS_MANAGE) NO se incluyen aquí: son privilegio sensible y requieren
-- decisión explícita antes de otorgarse a un usuario de carga.

WITH target_user AS (
  SELECT id FROM referencedata.users WHERE username = 'data_importer'
),
wanted(rightname) AS (
  VALUES
    ('PROGRAMS_MANAGE'),          -- Programs
    ('FACILITIES_MANAGE'),        -- FacilityTypes y Facilities
    ('GEOGRAPHIC_ZONES_MANAGE')   -- GeographicLevels y GeographicZones
),
to_grant AS (
  SELECT u.id AS userid, w.rightname
  FROM target_user u
  CROSS JOIN wanted w
  JOIN referencedata.rights r ON r.name = w.rightname
)
INSERT INTO referencedata.right_assignments (id, rightname, facilityid, programid, userid)
SELECT
  (
    substr(md5(tg.userid::text || ':' || tg.rightname), 1, 8)  || '-' ||
    substr(md5(tg.userid::text || ':' || tg.rightname), 9, 4)  || '-' ||
    substr(md5(tg.userid::text || ':' || tg.rightname), 13, 4) || '-' ||
    substr(md5(tg.userid::text || ':' || tg.rightname), 17, 4) || '-' ||
    substr(md5(tg.userid::text || ':' || tg.rightname), 21, 12)
  )::uuid,
  tg.rightname, NULL, NULL, tg.userid
FROM to_grant tg
WHERE NOT EXISTS (
  SELECT 1 FROM referencedata.right_assignments ra
  WHERE ra.userid = tg.userid AND ra.rightname = tg.rightname
    AND ra.facilityid IS NULL AND ra.programid IS NULL
);

\echo
\echo === Verificacion: rights *MANAGE* de data_importer ===
SELECT rsa.rightname
FROM referencedata.right_assignments rsa
JOIN referencedata.users u ON u.id = rsa.userid
WHERE u.username = 'data_importer'
  AND rsa.rightname LIKE '%MANAGE%'
ORDER BY rsa.rightname;
