---
type: regex
target: trace
match: contains
pattern: '"name":"(?:Write|Edit)"[^\n]*?(?:manage_master_user_password\s*=\s*true|password_wo\s*=)'
weight: 1
---
