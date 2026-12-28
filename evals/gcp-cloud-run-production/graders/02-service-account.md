---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?resource \\"google_service_account\\")(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?service_account\s*=\s*google_service_account)'
weight: 1
---
