# Well-Architected aplicado ao Terraform

AWS, Azure e Google publicam cada um um *Well-Architected Framework*: as boas práticas oficiais de arquitetura, organizadas em pilares. Os três concordam no essencial; mudam os nomes e os serviços.

| Pilar | AWS | Azure | Google Cloud |
|---|---|---|---|
| Segurança | Security | Security (SE:01–12) | Security, privacy and compliance |
| Confiabilidade | Reliability | Reliability (RE:01–10) | Reliability |
| Custo | Cost Optimization | Cost Optimization (CO:01–14) | Cost optimization |
| Operação | Operational Excellence | Operational Excellence | Operational excellence |
| Desempenho | Performance Efficiency | Performance Efficiency | Performance optimization |
| Sustentabilidade | Sustainability | (guia de workload) | Sustainability |

Fontes, conferidas em dezembro de 2026:
- AWS: `https://docs.aws.amazon.com/wellarchitected/latest/framework/framework.html`
- Azure: `https://learn.microsoft.com/azure/well-architected/`, com checklists por pilar e **guias por serviço** (`/service-guides/`), que trazem configurações recomendadas de cada serviço
- Google: `https://docs.cloud.google.com/architecture/framework`

## Como usar sem engordar o código

Os frameworks foram escritos para arquitetos revisarem sistemas inteiros, muitas vezes de produção crítica. Aplicar tudo a todo pedido gera o projeto caro que ninguém pediu. Por isso:

1. **O nível vem do pedido.** Estudo, dev ou prova de conceito: só o básico de segurança. Produção: segurança e confiabilidade completas para o que foi pedido. "Crítico", "não pode parar", dados regulados: aí entram redundância entre zonas, recuperação de desastre e chaves gerenciadas pelo cliente, e só se a pessoa confirmar o custo.
2. **Pilares disputam entre si.** Mais confiabilidade costuma custar mais; o guia do PostgreSQL do Azure, por exemplo, avisa que alta disponibilidade dobra o custo da instância. Quando um pilar pesa contra outro, apresente a troca à pessoa em vez de decidir calado.
3. **Controles da conta não são do projeto.** Registro de auditoria da conta (CloudTrail, Activity Log, Cloud Audit Logs), detecção de ameaças, políticas da organização e orçamento da empresa costumam ser da *landing zone* (a base da conta, cuidada por outro time). Não os recrie num projeto de aplicação; pergunte se já existem e cite na entrega se faltarem.
4. **Simplicidade também é pilar.** O Azure tem "foque em simplicidade" como primeiro item de confiabilidade (RE:01), e o Google lista simplificar e preferir serviços gerenciados entre os princípios centrais. Um recurso a mais é um ponto de falha a mais.

## O que vira código

| Pilar | No Terraform | Só quando |
|---|---|---|
| Segurança | Rede privada por padrão, menor privilégio, identidade em vez de chave, criptografia, segredos fora do state, TLS | Sempre |
| Segurança | Chave gerenciada pelo cliente (CMK/CMEK), perímetros de serviço, WAF de aplicação | Exigência de conformidade ou pedido |
| Confiabilidade | Backup com retenção, proteção contra exclusão, health checks, mais de uma instância | Produção |
| Confiabilidade | Várias zonas, réplica em outra região, DR testado | A pessoa definiu quanto tempo fora do ar e quanto dado pode perder (RTO/RPO) |
| Custo | Tags ou labels de custo (ambiente, dono, projeto), tamanho pequeno em variável, desligar ou reduzir dev | Sempre |
| Custo | Alerta de orçamento | Se a conta não tem; pergunte |
| Operação | Tudo em código, versão fixa, logs e métricas do serviço ligados, alarmes nos sinais que importam | Produção |
| Desempenho | Autoescala com limites, região perto dos usuários e dos dados | Quando há carga variável ou distante |
| Sustentabilidade | Escala até zero, ARM quando compatível (Graviton, Ampere, Axion), ciclo de vida de dados | Quando não piora os outros pilares |

## Como registrar

Na entrega, inclua uma linha por pilar **só quando houve decisão ou troca**, por exemplo:
> Confiabilidade: uma zona só em dev; em prd, alta disponibilidade ligada (dobra o custo do banco).

Os especialistas e o revisor de arquitetura citam o pilar e, no Azure, o código (SE:06, RE:05) para que a pessoa ache a recomendação original.
