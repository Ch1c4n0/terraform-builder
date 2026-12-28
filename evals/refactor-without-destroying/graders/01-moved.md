---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?from\s*=\s*aws_s3_bucket\.bucket\[0\])(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?from\s*=\s*aws_s3_bucket\.bucket\[1\])(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?from\s*=\s*aws_s3_bucket\.bucket\[2\])'
weight: 1
---
