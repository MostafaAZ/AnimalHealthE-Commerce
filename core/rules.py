"""Business rules of Exhibit #4, held per country (FR-114).

Every time limit and threshold in the marketplace is read from here, so a
Country Manager can change it without a code change.
"""
from decimal import Decimal

# key: (name, default, unit, description, used by)
DEFAULT_RULES = {
    "near_expiry_days": ("Near-expiry window", 180, "days",
                         "A batch with this many days or less to expiry is flagged near-expiry.",
                         "FR-51"),
    "min_sellable_days": ("Minimum sellable shelf life", 30, "days",
                          "Batches with less shelf life are not sold and their deals end.",
                          "FR-42, FR-55"),
    "max_deal_ratio": ("Maximum deal price ratio", 90, "% of regular price",
                       "A deal price may not be higher than this share of the regular price.",
                       "FR-53"),
    "accept_hours": ("Seller acceptance window", 24, "hours",
                     "Orders not accepted in this time are cancelled and their stock released.",
                     "FR-78"),
    "pay_hours": ("Bank transfer payment window", 48, "hours after acceptance",
                  "Unpaid bank transfer orders expire after this time.", "FR-84"),
    "receipt_confirm_hours": ("Seller receipt confirmation window", 24, "hours",
                              "Sellers are reminded to confirm a receipt within this time.",
                              "FR-86"),
    "return_days": ("Return window", 7, "days after delivery",
                    "Buyers may request a return for this long after delivery.", "FR-101"),
    "return_response_hours": ("Seller response to return", 48, "hours",
                              "After this time without an answer the buyer may open a dispute.",
                              "FR-102"),
    "auto_complete_days": ("Automatic completion", 3, "days after delivery",
                           "Delivered orders with no return or dispute complete after this.",
                           "FR-98"),
    "cod_max_value": ("Maximum COD order value", 5000, "currency units",
                      "Orders above this total cannot be paid cash on delivery.", "FR-88"),
    "cod_refusal_limit": ("Refused COD deliveries before COD is withdrawn", 2, "refusals",
                          "A buyer who refuses more deliveries than this loses COD.", "FR-88"),
    "grace_days": ("Subscription grace period", 14, "days",
                   "A shop's listings stay visible this long after its subscription ends.",
                   "FR-30"),
    "doc_reminder_days": ("Document expiry reminder", 30, "days before",
                          "Buyers and sellers are reminded this long before a document expires.",
                          "FR-22"),
    "low_stock": ("Low-stock threshold", 5, "units",
                  "Listings at or below this quantity show 'N left'.", "FR-49"),
}

COUNTRY_DEFAULTS = {
    "EG": {"cod_max_value": 20000},
    "SA": {"cod_max_value": 5000},
    "KW": {"cod_max_value": 400},
    "AE": {"cod_max_value": 5000},
}


def rule(country, key):
    """The current value of a rule in a country, as a Decimal."""
    from .models import BusinessRule

    if country is not None:
        value = BusinessRule.objects.filter(country=country, key=key).values_list(
            "value", flat=True).first()
        if value is not None:
            return value
        override = COUNTRY_DEFAULTS.get(country.code, {}).get(key)
        if override is not None:
            return Decimal(override)
    return Decimal(DEFAULT_RULES[key][1])


def rule_int(country, key):
    return int(rule(country, key))


def ensure_rules(country):
    from .models import BusinessRule

    for key, spec in DEFAULT_RULES.items():
        default = COUNTRY_DEFAULTS.get(country.code, {}).get(key, spec[1])
        BusinessRule.objects.get_or_create(country=country, key=key,
                                           defaults={"value": Decimal(default)})
