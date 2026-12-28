---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?ipv4_enabled\s*=\s*false)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?(?:ENCRYPTED_ONLY|TRUSTED_CLIENT_CERTIFICATE_REQUIRED))'
weight: 1
---
