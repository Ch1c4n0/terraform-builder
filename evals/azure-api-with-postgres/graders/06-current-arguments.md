---
type: regex
target: trace
match: not_contains
pattern: '"name":"(?:Write|Edit)"[^\n]*?(?:private_dns_zone_name\s*=|service_endpoints\s*=)'
weight: 1
---
