# Testes com `terraform test`

Vale para módulos reutilizáveis, condicionais e validações. Não teste se o provider funciona (criar bucket com nome X e conferir se o nome é X não prova nada): teste a **sua** lógica.

`terraform test` por padrão executa `apply` e **cria recursos reais**. Com `mock_provider` (Terraform 1.7+), os providers são simulados: sem conta, sem custo. O `validate.py` só roda testes em que todo arquivo tem `mock_provider`; simule **todos** os providers usados.

`tests/main.tftest.hcl`:

```hcl
mock_provider "aws" {}

variables {
  name        = "app"
  environment = "dev"
}

run "sem_protecao_em_dev" {
  command = plan

  assert {
    condition     = aws_db_instance.main.deletion_protection == false
    error_message = "Dev não deve ter proteção contra exclusão."
  }
}

run "recusa_ambiente_invalido" {
  command = plan

  variables {
    environment = "banana"
  }

  expect_failures = [var.environment]
}
```

- Com `command = plan`, atributos que só existem após a criação (como `arn`) ficam desconhecidos: não os use no `assert`.
- O mock inventa textos aleatórios. Se um recurso exige formato válido (ARN, JSON de política), defina com `mock_resource` ou `mock_data` e `defaults`.
- Dois ou três testes bons bastam: caminho normal, cada lado da condicional e uma entrada inválida.
