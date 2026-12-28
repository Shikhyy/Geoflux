# Frozen revision

The local competition core revision is `72aab9d7f62994bd918ddc850c103f9ae2623317`.
The strategy configuration is pinned by the research service. The holdout registry
also fingerprints the actual Git HEAD, code, configuration, inputs and runtime versions
at registration. Any later commit changes HEAD and must precede registration.

The working tree must have no changes to `packages/engine/src` or `config` when the
holdout is registered or run. No holdout has been registered. No remote was pushed.

Strategy SHA-256: `e83bc6d6b8aad8880d22f8b7ba00b754d611be4b933a8515be0fe7730a670a8b`

Reference costs SHA-256: `9e085a0acaf828566ebb3ef45f9b6cfbbe89ec4ebea869c3175a6ff2495898ba`

This documentation-only follow-up commit records the core revision. Use the current
HEAD for preregistration and preserve the generated run manifest. No historical
holdout has been registered or consumed.
