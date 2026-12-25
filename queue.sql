-- Assign each endpoint alert to its nearest preceding identity alert.
WITH candidates AS (
 SELECT e.id AS endpoint, i.id AS identity_id,
        row_number() OVER (PARTITION BY e.id ORDER BY i.ts DESC, i.id) AS choice
 FROM alerts e JOIN alerts i ON e.host=i.host AND e.account=i.account
 WHERE e.source='Endpoint' AND i.source='Identity'
 AND e.ts-i.ts BETWEEN 0 AND 900
)
SELECT a.id, a.ts, a.host, a.account, a.signal,
       coalesce(c.identity_id,a.id) AS case_id
FROM alerts a LEFT JOIN candidates c ON a.id=c.endpoint AND c.choice=1
ORDER BY a.ts, a.id;
