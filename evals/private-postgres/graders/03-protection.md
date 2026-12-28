---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?storage_encrypted\s*=\s*true)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?backup_retention_period\s*=\s*(?:[1-9]|var\.))(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?deletion_protection\s*=\s*(?:true|var\.))'
weight: 1
---
