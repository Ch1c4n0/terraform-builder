---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?block_public_acls\s*=\s*true)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?block_public_policy\s*=\s*true)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?ignore_public_acls\s*=\s*true)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?restrict_public_buckets\s*=\s*true)'
weight: 1
---
