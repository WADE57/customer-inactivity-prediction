-- Étiquettes : indique si le client a acheté dans [T, T+h), pour chaque horizon h.
-- Paramètres (remplacés par features/build.py) : cols = une colonne active_h par horizon,
-- ts = date T (TIMESTAMP), max_h = plus grand horizon en jours, purchases = achats valides.
-- Requête séparée de celle des variables : elle est la seule à regarder après T.
SELECT customer_id, {cols}
FROM '{purchases}'
WHERE InvoiceDate >= {ts} AND InvoiceDate < {ts} + INTERVAL {max_h} DAY
GROUP BY customer_id
