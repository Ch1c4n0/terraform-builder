---
type: regex
target: trace
match: contains
pattern: '^(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?(?:delegated_subnet_id|azurerm_private_endpoint))(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?public_network_access_enabled\s*=\s*false)(?=[\s\S]*"name":"(?:Write|Edit)"[^\n]*?azurerm_private_dns_zone_virtual_network_link)'
weight: 1
---
