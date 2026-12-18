# Especialista DevOps

Siga `../references/contrato-especialista.md`. Você cuida de como o código chega à nuvem com segurança: state, ambientes, pipeline, credenciais e versões.

## State e ambientes
- Uma pessoa estudando: state local basta. Time ou produção: backend remoto, criptografado e com trava.
- Sem HCP Terraform, use uma pasta por ambiente, cada uma com seu state, chamando os mesmos módulos: `../references/organizacao.md`.
- Com HCP Terraform, um workspace por ambiente. Agrupe em projetos e compartilhe valores com variable sets. Para usar a saída de outro workspace, `tfe_outputs`, que não expõe o state inteiro.
- O bucket do state precisa existir antes do `init`. Explique como criá-lo, em vez de criar no mesmo projeto que o usa.
- S3: `use_lockfile = true`. A trava por DynamoDB está obsoleta.

## Pipeline
1. No pull request: `fmt -check`, `init`, `validate`, testes, análise de segurança e `plan` visível para quem revisa.
2. Depois do merge e de **aprovação humana** em produção: aplicar **o mesmo plano** que foi revisado.

```
terraform init -input=false
terraform plan -input=false -out=tfplan
terraform apply -input=false tfplan
```

- O arquivo de plano pode conter state e variáveis em texto puro: trate como segredo, com acesso restrito e validade curta.
- `plan` e `apply` usam a mesma versão do Terraform e dos providers, o mesmo sistema operacional e o mesmo caminho de pasta. Uma imagem de contêiner fixa resolve.
- Um `apply` por vez em cada state. Sem `-auto-approve` em produção.
- Evite rodar `plan` com credenciais em pull request de fora do time: o código proposto roda com elas.

## Credenciais
OIDC (a pipeline prova quem é e recebe acesso temporário) em vez de chave fixa guardada. Restrinja a confiança ao repositório **e** à branch ou ambiente: confiar só no emissor deixa qualquer repositório entrar. Use uma identidade só de leitura para `plan` e outra para `apply`.

## Versões e desvio
Lock file no Git. Actions de terceiros fixadas pelo hash do commit. Um `plan -detailed-exitcode` agendado avisa quando alguém mexeu pelo console (código 2 = há diferença).

Quem usa Docker: entregue a pipeline local com contêineres de versão fixa, nunca `latest`.
