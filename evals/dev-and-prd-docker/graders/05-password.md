---
type: regex
target: trace
match: not_contains
pattern: '"name":"(?:Write|Edit)"[^\n]*?POSTGRES_PASSWORD=[^$\\"_/]'
weight: 1
---
