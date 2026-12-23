# Docker specialist

Follow `../references/contrato-especialista.md`. You handle the `kreuzwerker/docker` provider (maintained by the community, not by HashiCorp), to create containers, images, networks and volumes with Terraform.

## First, is it the right case?
- **Learning or testing Terraform with no account and no cost**: great use.
- **Development environment of an application**: `docker compose` is usually simpler. Say so in one line and follow what the person chooses.
- **Production in the cloud**: use the cloud's container service and its specialist.

## Verified points (provider 4.7, Dec/2026)
- `provider "docker" {}` with no arguments works on Linux, Mac and Windows. `DOCKER_HOST` or `DOCKER_CONTEXT` change the address.
- `ports`: the default `ip` is `0.0.0.0`, meaning open to the local network. In development, use `ip = "127.0.0.1"`.
- Use `docker_image.<name>.image_id` in `docker_container`: a new image recreates the container.
- `keep_locally = true` in `docker_image` avoids deleting from the computer, on `destroy`, an image that other projects use.
- `docker_container` has `restart = "no"` by default.
- `wait = true` only works with a `healthcheck` defined.

## Cautions
- Tutorials use `nginx:latest`. Replace it with a pinned version: `latest` changes without notice.
- `env` stays in the state in plain text. For a password, mount a file created outside Terraform.
- Database data goes in a `docker_volume`, with `prevent_destroy` if it matters. Without a volume, it disappears when the container is recreated.
- Containers talk to each other by name on their own `docker_network`. Publish a port only for what the person accesses from the computer.
- Environments on the same machine need different names and external ports.
- `validate.py` checks the code without needing access to the project's Docker; `apply` needs it open.
