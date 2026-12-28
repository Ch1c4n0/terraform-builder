---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?aws_s3_bucket_lifecycle_configuration)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?days\s*=\s*(?:90|var\.))'
weight: 1
---
