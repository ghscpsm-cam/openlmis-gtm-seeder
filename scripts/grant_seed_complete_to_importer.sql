\echo === Grant rights para sembrar el set guatemala-complete con data_importer ===
-- Extiende grant_refdata_manage_to_importer.sql con los rights que exige el set
-- guatemala-complete (orderables, FTAP, schedules, supervisory nodes, requisition
-- groups, supply lines, razones/orígenes/destinos de stock, CCE, lots).
-- Mismo patrón idempotente. Excluye deliberadamente USERS_MANAGE, USER_ROLES_MANAGE
-- y SERVICE_ACCOUNTS_MANAGE (privilegio sensible).

WITH target_user AS (
  SELECT id FROM referencedata.users WHERE username = 'data_importer'
),
wanted(rightname) AS (
  VALUES
    ('PROGRAMS_MANAGE'), ('FACILITIES_MANAGE'), ('GEOGRAPHIC_ZONES_MANAGE'),
    ('ORDERABLES_MANAGE'), ('FACILITY_APPROVED_ORDERABLES_MANAGE'),
    ('PROCESSING_SCHEDULES_MANAGE'), ('SUPERVISORY_NODES_MANAGE'),
    ('REQUISITION_GROUPS_MANAGE'), ('SUPPLY_LINES_MANAGE'),
    ('STOCK_CARD_LINE_ITEM_REASONS_MANAGE'), ('STOCK_ADJUSTMENT_REASONS_MANAGE'),
    ('STOCK_SOURCES_MANAGE'), ('STOCK_DESTINATIONS_MANAGE'),
    ('STOCK_ORGANIZATIONS_MANAGE'), ('CCE_MANAGE'), ('LOTS_MANAGE')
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

\echo === Verificacion: rights MANAGE de data_importer ===
SELECT rsa.rightname
FROM referencedata.right_assignments rsa
JOIN referencedata.users u ON u.id = rsa.userid
WHERE u.username = 'data_importer' AND rsa.rightname LIKE '%MANAGE%'
ORDER BY rsa.rightname;
