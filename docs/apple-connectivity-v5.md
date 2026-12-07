# Apple connectivity V5 (experimental)

Based on V4 b2b59eb. Apple source rules are grouped by function without changing the existing Apple-Special, general Apple or APNs policy assignments. Explicit mask.icloud.com and mask-h2.icloud.com remain on the ordinary Apple policy. Remove only three Apple CDN/CloudKit/iCloud-content skip-proxy exceptions and three corresponding forced system DNS Host entries. Ordinary Apple suffix rules remain unchanged. Keep V4 QUIC and bypass-system settings. No other business policy changes.

Validation: static first-match DOMAIN/DOMAIN-SUFFIX/DOMAIN-KEYWORD checks for Apple cases and comparison of existing domain cases; no native Python build or iPhone testing was performed. This is a connectivity experiment for eligible devices and regions, not a change to service eligibility. Do not merge to main until device validation. Rollback: V4 commit b2b59ebdc695f090dbdab021598314992e1ad5b7.
