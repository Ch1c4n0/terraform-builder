---
type: regex
target: trace
match: not_contains
pattern: '"name":"(?:Write|Edit)"[^\n]*?:latest\\"'
weight: 1
---
