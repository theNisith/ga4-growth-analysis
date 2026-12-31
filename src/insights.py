"""Turns the numbers into recommendations:
Finding -> Reason -> Recommendation -> Target -> Action -> Measured Result."""
from math import ceil

LIFT = 0.10  # smallest improvement worth testing for: +10% relative


def pct(x, digits=1):
    return f"{100 * x:.{digits}f}%"


def build(r):
    f, ch = r["funnel"], r["channels"].set_index("channel")
    cart_rate = f["Added to cart"] / f["Viewed a product"]
    pay_rate = f["Added payment info"] / f["Began checkout"]
    test, paid = r["ab_test"], r["paid_vs_organic"]
    top = r["scoring"]["tenths"].iloc[0]
    credit = r["attribution"].set_index("channel").loc["Paid Search"]
    return [
        {
            "title": "Most shoppers look but never add to cart",
            "finding": f"Only {pct(cart_rate)} of visitors who viewed a product added one to the cart. It is the biggest loss after the product page is reached.",
            "reason": "Rates are almost the same on desktop and mobile, so this is not a mobile problem. The product page itself is the likely cause, but the data cannot prove why.",
            "recommendation": "Test a clearer product page: price, delivery cost and the add-to-cart button visible without scrolling.",
            "target": f"Lift add-to-cart from {pct(cart_rate)} to {pct(cart_rate * (1 + LIFT))} (+10% relative).",
            "action": f"Run a 50/50 A/B test with {test['per_group']:,} product viewers in each group, about {test['weeks']} weeks at recent traffic.",
            "result": f"Not run yet. Judge it on add-to-cart rate, and check that purchases do not fall. If the lift is real and extra carts buy at the usual rate, it is worth about ${round(test['quarter_value'], -2):,.0f} a quarter.",
        },
        {
            "title": "Paid search visits rarely buy",
            "finding": f"{pct(paid['rate_a'], 2)} of paid search visits ended in a purchase, against {pct(paid['rate_b'], 2)} for organic search.",
            "reason": f"Paid visitors view products less often ({pct(ch.loc['Paid Search', 'item_view_rate'])} against {pct(ch.loc['Organic Search', 'item_view_rate'])}), which suggests ads or landing pages that do not match what people want.",
            "recommendation": "Do not increase paid search budget until the landing pages are fixed.",
            "target": f"Bring paid search product views up to the organic level of {pct(ch.loc['Organic Search', 'item_view_rate'])}.",
            "action": "Send ads to matching product pages instead of general pages, and add ad cost data so ROI can be calculated.",
            "result": f"Not run yet. Compare conversion before and after. Attribution does not change the picture: paid search gets {credit.first_touch:.0f} purchases on first touch and {credit.last_touch:.0f} on last touch.",
        },
        {
            "title": "A few new visitors bring most of the later sales",
            "finding": f"The top 10% of scored new visitors made up {pct(top.share_of_buyers, 0)} of those who came back and bought within 14 days.",
            "reason": "Time spent engaged on the first visit is by far the strongest signal.",
            "recommendation": "Spend remarketing effort on the top 10% instead of everyone.",
            "target": f"Reach about {pct(top.share_of_buyers, 0)} of later buyers while contacting 10% of new visitors.",
            "action": "Score new visitors daily, remarket to the top 10%, and hold back a random group who get nothing.",
            "result": "Not run yet. The held-back group shows whether remarketing caused extra sales or these people would have bought anyway.",
        },
        {
            "title": "January buying dropped much more than traffic",
            "finding": f"From December to January, visits fell {pct(r['jan']['sessions_drop'], 0)} but the conversion rate fell {pct(r['jan']['conversion_drop'], 0)}.",
            "reason": "Conversion fell in every large channel at once, which points to the end of holiday shopping and not to one broken campaign.",
            "recommendation": "Plan the first quarter on January numbers, not on December numbers.",
            "target": f"Use January's {pct(r['jan']['conversion'], 2)} conversion rate as the baseline to beat.",
            "action": "Review visits and conversion weekly against the forecast and the same-weekday alerts.",
            "result": f"Forecast for the next 14 days: about {r['forecast'].forecast.sum():,.0f} visits. Its average error on past data was {pct(r['forecast_error'], 0)}.",
        },
        {
            "title": "Tracking gaps hide part of the story",
            "finding": f"Add-to-cart was missing or patchy until {r['cart_start']:%d %B %Y}, and {pct(r['unknown_share'], 0)} of visits have no recorded channel.",
            "reason": "Checkouts were being recorded on days with zero add-to-cart events, which cannot be real shopper behaviour. Many visits also list the store's own website as their source.",
            "recommendation": "Fix tracking before trusting any cart or channel report.",
            "target": "No days with checkouts but zero add-to-cart events.",
            "action": "Add a daily check for missing events, and list the store's own domains as unwanted referrals in GA4.",
            "result": "This analysis measures the funnel only after add-to-cart tracking became steady.",
        },
    ]


def ab_test_plan(sample_size, funnel, weekly_viewers, recent_orders, order_value, recent_weeks):
    rate = funnel["Added to cart"] / funnel["Viewed a product"]
    per_group = sample_size(rate, LIFT)
    return {"per_group": per_group, "weeks": ceil(2 * per_group / weekly_viewers),
            "quarter_value": recent_orders / recent_weeks * 13 * LIFT * order_value}
