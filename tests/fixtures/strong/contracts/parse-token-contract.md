# Parse token contract

## Requires

- `token` is at most 4096 bytes and `now` is the current Unix time.
- The signing `key` is the 32-byte key named by the token header.

## Ensures

- If the signature over the token bytes does not verify with `key`,
  the result is a rejection error and no claims are returned.
- If the token expiry is before `now`, the result is a rejection
  error naming the expiry.
- Otherwise the returned claims equal the claims encoded in the
  token bytes, and the expiry is at least `now`.

## Assumptions

- The caller supplies a trustworthy `now`; clock skew is out of scope.
- The key store returns the real key for the header key id.

## Failure modes

- Malformed token bytes: rejection error, no partial claims.
- Unknown key id: rejection error, key id echoed for logging.
- Oversized token over 4096 bytes: rejection before signature work.
