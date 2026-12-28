---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Agent|Task)"[^\n]*?agents[\\/]+azure\.md)(?=[\s\S]*"name":"(?:Agent|Task)"[^\n]*?agents[\\/]+database\.md)'
weight: 1
---
