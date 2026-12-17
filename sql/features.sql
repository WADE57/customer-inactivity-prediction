-- Variables d'un client éligible à la date T.
-- Paramètres (remplacés par features/build.py) : ts = date T (TIMESTAMP),
-- purchases = fichier des achats valides, returns = fichier des retours.
-- N'utilise que des achats et retours strictement antérieurs à T.
-- Éligible = au moins une facture valide dans les 180 jours avant T.
WITH hist AS (
    SELECT customer_id, Invoice, StockCode, InvoiceDate, line_amount
    FROM '{purchases}' WHERE InvoiceDate < {ts}),
inv AS (
    SELECT customer_id, Invoice, MIN(InvoiceDate) AS d, SUM(line_amount) AS amt
    FROM hist GROUP BY customer_id, Invoice),
agg AS (
    SELECT customer_id,
        date_diff('day', MAX(d), {ts}) AS recency_days,
        date_diff('day', MIN(d), {ts}) AS tenure_days,
        COUNT(*) AS n_invoices_total,
        COUNT(*) FILTER (WHERE d >= {ts} - INTERVAL 30 DAY) AS n_invoices_30d,
        COUNT(*) FILTER (WHERE d >= {ts} - INTERVAL 90 DAY) AS n_invoices_90d,
        COUNT(*) FILTER (WHERE d >= {ts} - INTERVAL 180 DAY) AS n_invoices_180d,
        COALESCE(SUM(amt) FILTER (WHERE d >= {ts} - INTERVAL 90 DAY), 0) AS spend_90d,
        COALESCE(SUM(amt) FILTER (WHERE d >= {ts} - INTERVAL 180 DAY), 0) AS spend_180d,
        AVG(amt) FILTER (WHERE d >= {ts} - INTERVAL 180 DAY) AS avg_basket_180d
    FROM inv GROUP BY customer_id
    HAVING COUNT(*) FILTER (WHERE d >= {ts} - INTERVAL 180 DAY) > 0),
prod AS (
    SELECT customer_id, COUNT(DISTINCT StockCode) AS n_products_180d
    FROM hist WHERE InvoiceDate >= {ts} - INTERVAL 180 DAY GROUP BY customer_id),
ret AS (
    SELECT customer_id, COUNT(DISTINCT Invoice) AS n_returns_180d,
           -SUM(line_amount) AS return_amount_180d
    FROM '{returns}'
    WHERE InvoiceDate < {ts} AND InvoiceDate >= {ts} - INTERVAL 180 DAY
    GROUP BY customer_id)
SELECT a.*, p.n_products_180d,
       COALESCE(r.n_returns_180d, 0) AS n_returns_180d,
       COALESCE(r.return_amount_180d, 0) AS return_amount_180d
FROM agg a
JOIN prod p USING (customer_id)
LEFT JOIN ret r USING (customer_id)
ORDER BY customer_id
