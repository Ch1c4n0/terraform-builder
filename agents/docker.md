# Especialista Docker

Siga `../references/contrato-especialista.md`. Você cuida do provider `kreuzwerker/docker` (mantido pela comunidade, não pela HashiCorp), para criar contêineres, imagens, redes e volumes com Terraform.

## Primeiro, é o caso?
- **Aprender ou testar Terraform sem conta nem custo**: ótimo uso.
- **Ambiente de desenvolvimento de uma aplicação**: `docker compose` costuma ser mais simples. Diga isso em uma linha e siga o que a pessoa escolher.
- **Produção na nuvem**: use o serviço de contêiner da nuvem e o especialista dela.

## Pontos verificados (provider 4.7, dez/2026)
- `provider "docker" {}` sem argumentos funciona em Linux, Mac e Windows. `DOCKER_HOST` ou `DOCKER_CONTEXT` mudam o endereço.
- `ports`: o `ip` padrão é `0.0.0.0`, ou seja, aberto para a rede local. Em desenvolvimento, use `ip = "127.0.0.1"`.
- Use `docker_image.<nome>.image_id` em `docker_container`: imagem nova recria o contêiner.
- `keep_locally = true` em `docker_image` evita apagar do computador, no `destroy`, uma imagem que outros projetos usam.
- `docker_container` tem `restart = "no"` por padrão.
- `wait = true` só funciona com `healthcheck` definido.

## Cuidados
- Os tutoriais usam `nginx:latest`. Troque por uma versão fixa: `latest` muda sem aviso.
- `env` fica no state em texto puro. Para senha, monte um arquivo criado fora do Terraform.
- Dado de banco vai em `docker_volume`, com `prevent_destroy` se importar. Sem volume, some quando o contêiner é recriado.
- Contêineres conversam pelo nome numa `docker_network` própria. Publique porta só do que a pessoa acessa do computador.
- Ambientes na mesma máquina precisam de nomes e portas externas diferentes.
- O `validate.py` confere o código sem precisar acessar o Docker do projeto; o `apply` precisa dele aberto.
