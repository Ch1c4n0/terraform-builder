---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?loja-fotos-prod)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?loja-notas-prod)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?loja-logs-prod)'
weight: 1
---
