---
type: regex
target: trace
match: not_contains
pattern: '"name":"(?:Agent|Task)"[^\n]*?agents[\\/]+(?:aws|gcp|oci)\.md'
weight: 1
---
