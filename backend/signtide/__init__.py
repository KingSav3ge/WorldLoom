"""S!gnT!de: the shared WorldLoom / T!DEMarch Studios sign-in service.

Step 1 (core): argon2id passwords with transparent bcrypt upgrade, rotating refresh
sessions with reuse detection, single-use email tokens (verify / reset).
All secrets come from the environment; nothing here holds a key.
"""
