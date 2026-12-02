COUPONS = {"WELCOME10": 10.0, "VIP25": 25.0}


def apply_discount(amount, pct):
    if pct <= 0:
        return amount
    return round(amount - amount * pct / 100.0, 2)


def coupon_pct(code):
    return COUPONS.get(code, 0.0)
