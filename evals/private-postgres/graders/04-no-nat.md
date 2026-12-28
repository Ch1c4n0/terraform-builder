---
type: regex
target: trace
match: not_contains
pattern: '"name":"(?:Write|Edit)"[^\n]*?resource \\"aws_nat_gateway\\"'
weight: 1
---
