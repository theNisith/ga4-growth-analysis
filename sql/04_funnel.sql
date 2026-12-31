-- Visitor funnel. A visitor counts at a step only if they also did every step before it.
WITH visitor AS (
    SELECT user_id,
           bool_or(viewed_item)    AS viewed,
           bool_or(added_to_cart)  AS carted,
           bool_or(began_checkout) AS checkout,
           bool_or(added_payment)  AS payment,
           bool_or(purchased)      AS purchased
    FROM sessions
    WHERE session_date >= DATE '{start}'
    GROUP BY user_id
)
SELECT count(*)                                                                    AS "Visited",
       count(*) FILTER (viewed)                                                    AS "Viewed a product",
       count(*) FILTER (viewed AND carted)                                         AS "Added to cart",
       count(*) FILTER (viewed AND carted AND checkout)                            AS "Began checkout",
       count(*) FILTER (viewed AND carted AND checkout AND payment)                AS "Added payment info",
       count(*) FILTER (viewed AND carted AND checkout AND payment AND purchased)  AS "Purchased"
FROM visitor;
