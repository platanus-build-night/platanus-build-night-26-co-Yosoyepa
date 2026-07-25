"""Deterministic CloudPath services.

Each service turns a validated request envelope into a validated response using
only the curated contract data in `product/contracts`: the blueprint, the demo
fixtures, the AWS source catalog, and the adaptation matrix. Nothing here calls
a provider, reads credentials, or mutates state, so the judged demo path works
offline and every answer is reproducible.
"""
