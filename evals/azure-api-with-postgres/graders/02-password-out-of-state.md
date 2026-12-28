---
type: regex
target: trace
match: contains
pattern: '"name":"(?:Write|Edit)"[^\n]*?(?:administrator_password_wo|active_directory_auth_enabled\s*=\s*true)'
weight: 1
---
