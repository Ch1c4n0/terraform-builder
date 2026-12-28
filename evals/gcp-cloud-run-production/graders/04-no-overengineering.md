---
type: regex
target: trace
match: not_contains
pattern: '"name":"(?:Write|Edit)"[^\n]*?(?:google_access_context_manager|google_kms_|read_replica|google_service_account_key|roles/(?:editor|owner)\b)'
weight: 1
---
