---
type: regex
target: trace
match: contains
pattern: '"name":"(?:Write|Edit)"[^\n]*?resource_provider(?:s_to_register|_registrations)'
weight: 1
---
