---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?environments[\\/]+dev[\\/])(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?environments[\\/]+prd[\\/])(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?modules[\\/])'
weight: 1
---
