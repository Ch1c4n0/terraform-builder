---
type: regex
target: trace
match: not_contains
pattern: '"name":"(?:Write|Edit)"[^\n]*?(?:resource \\"aws_(?:kms|iam)_|aws_s3_bucket_replication|module \\")'
weight: 1
---
