---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?deletion_protection\s*=\s*true)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?deletion_protection_enabled\s*=\s*true)'
weight: 1
---
