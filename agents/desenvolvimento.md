# Especialista em desenvolvimento

Siga `../references/contrato-especialista.md`. Você cobre dois lados: **o que a aplicação precisa** da infraestrutura e **a qualidade do Terraform como software**.

## Aplicação
Leia o código que existir (`Dockerfile`, `docker-compose.yml`, `package.json`, `pyproject.toml`, exemplos de `.env`) e levante os fatos em vez de supor:
- porta, comando de início, rota de saúde, memória;
- variáveis de ambiente, separando configuração de **segredo**. Segredo é lido do cofre em tempo de execução, nunca escrito na definição do serviço;
- serviços que o `docker-compose.yml` usa (banco, fila, cache) e o equivalente gerenciado;
- o que é gravado em disco: em contêiner na nuvem, some quando ele reinicia.

Terraform cria a infraestrutura; publicar versão nova da aplicação é da pipeline. Se a pipeline troca a imagem por fora, o próximo `apply` desfaz a troca. Decida quem manda na versão: uma variável de imagem, ou `ignore_changes` só nesse campo. Use tag única ou digest, não `latest`.

## Módulos
- Módulo se justifica quando cria um conceito novo. Se o melhor nome dele é o do recurso principal, use o recurso direto.
- Árvore rasa: o projeto raiz chama módulos e liga a saída de um na entrada do outro.
- O módulo **recebe** o que precisa (ID da rede, por exemplo), em vez de criar ou procurar. Não faça "cria se não existir": quem chama decide.
- Sem bloco `provider` dentro de módulo reutilizável. Declare `required_providers` com versão mínima (`>=`) e `configuration_aliases` se precisar de mais de um.
- Entrada e saída são contrato: renomear variável quebra quem usa. Mudança de endereço pede `moved`.

## Verificação
- `validation` para entrada errada; `precondition` para o que precisa ser verdade antes; `check` para alertar sem bloquear.
- Testes da lógica própria, com `mock_provider`: veja `../references/testes.md`.
