\echo === Grant seed rights to admin for DEV seeder tests ===
-- Development helper for a clean OpenLMIS baseline.
-- Grants only the reference-data rights needed by the Guatemala base seed.

WITH target_user AS (
  SELECT id FROM referencedata.users WHERE username = 'admin'
),
wanted(name) AS (
  VALUES
    ('PROGRAMS_MANAGE'),
    ('FACILITIES_MANAGE'),
    ('GEOGRAPHIC_ZONES_MANAGE'),
    ('ORDERABLES_MANAGE')
),
to_grant AS (
  SELECT u.id AS userid, w.name AS rightname
  FROM target_user u
  CROSS JOIN wanted w
  JOIN referencedata.rights r ON r.name = w.name
)
INSERT INTO referencedata.right_assignments (id, rightname, facilityid, programid, userid)
SELECT
  (
    substr(md5(tg.userid::text || ':seed:' || tg.rightname), 1, 8)  || '-' ||
    substr(md5(tg.userid::text || ':seed:' || tg.rightname), 9, 4)  || '-' ||
    substr(md5(tg.userid::text || ':seed:' || tg.rightname), 13, 4) || '-' ||
    substr(md5(tg.userid::text || ':seed:' || tg.rightname), 17, 4) || '-' ||
    substr(md5(tg.userid::text || ':seed:' || tg.rightname), 21, 12)
  )::uuid,
  tg.rightname, NULL, NULL, tg.userid
FROM to_grant tg
WHERE NOT EXISTS (
  SELECT 1 FROM referencedata.right_assignments ra
  WHERE ra.userid = tg.userid AND ra.rightname = tg.rightname
    AND ra.facilityid IS NULL AND ra.programid IS NULL
);

\echo
\echo === Verification: admin *MANAGE* rights ===
SELECT u.username, ra.rightname
FROM referencedata.right_assignments ra
JOIN referencedata.users u ON u.id = ra.userid
WHERE u.username = 'admin' AND ra.rightname LIKE '%MANAGE%'
ORDER BY ra.rightname;
