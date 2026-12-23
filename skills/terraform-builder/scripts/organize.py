#!/usr/bin/env python3
"""Separa os blocos de uma pasta Terraform em um arquivo por recurso (s3.tf, rds.tf, vpc.tf...).

O main.tf fica so com o bloco terraform (versoes) e a configuracao do provider
(sem provider, como num modulo, o bloco terraform fica em terraform.tf); cada chamada de modulo vai para <nome-do-modulo>.tf.

Uso: python3 organize.py PASTA [PASTA...] [--by service|area] [--write]

Sem --write, so mostra o que faria. O Terraform le todos os .tf da pasta como um so, entao
trocar um bloco de arquivo nao muda a infraestrutura. Nenhum bloco e editado.
"""
import argparse
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

from hcl_blocks import HclError, parse, read, tf_files

FIXED = {"terraform": "main", "provider": "main", "variable": "variables",
         "output": "outputs", "locals": "locals", "check": "checks",
         "moved": "moved", "removed": "moved", "import": "imports"}

# (servico, area): prefixos do tipo do recurso. Vale o prefixo mais longo.
GROUPS = {
    ("vpc", "network"): "aws_vpc aws_subnet aws_route aws_internet_gateway aws_nat_gateway aws_eip "
                        "aws_network_acl aws_egress_only aws_default_ aws_flow_log google_compute_network "
                        "google_compute_subnetwork google_compute_router google_compute_address "
                        "google_compute_global_address google_service_networking google_vpc_access",
    ("vnet", "network"): "azurerm_virtual_network azurerm_subnet azurerm_network_ azurerm_nat_gateway "
                         "azurerm_public_ip azurerm_private_ azurerm_route",
    ("vcn", "network"): "oci_core_vcn oci_core_subnet oci_core_internet_gateway oci_core_nat_gateway "
                        "oci_core_service oci_core_route oci_core_default_ oci_core_drg",
    ("security_groups", "network"): "aws_security_group aws_vpc_security_group aws_default_security_group "
                                    "azurerm_network_security_ azurerm_subnet_network_security_group "
                                    "oci_core_security_list oci_core_default_security_list "
                                    "oci_core_network_security_group",
    ("firewall", "network"): "google_compute_firewall",
    ("load_balancer", "network"): "aws_lb aws_alb azurerm_lb azurerm_application_gateway "
                                  "oci_load_balancer oci_network_load_balancer "
                                  "google_compute_backend google_compute_url_map google_compute_target "
                                  "google_compute_global_forwarding google_compute_forwarding "
                                  "google_compute_managed_ssl google_compute_health_check "
                                  "google_compute_region_network_endpoint",
    ("dns", "network"): "aws_route53 azurerm_dns azurerm_private_dns google_dns oci_dns",
    ("ec2", "compute"): "aws_instance aws_launch_template aws_autoscaling aws_ami aws_key_pair aws_ebs "
                        "aws_volume_attachment",
    ("vm", "compute"): "azurerm_linux_virtual_machine azurerm_windows_virtual_machine "
                       "azurerm_virtual_machine azurerm_managed_disk google_compute_instance "
                       "google_compute_disk google_compute_image oci_core_instance oci_core_image "
                       "oci_core_volume oci_core_boot_volume",
    ("ecs", "compute"): "aws_ecs aws_appautoscaling",
    ("ecr", "compute"): "aws_ecr",
    ("eks", "compute"): "aws_eks",
    ("lambda", "compute"): "aws_lambda",
    ("aks", "compute"): "azurerm_kubernetes",
    ("gke", "compute"): "google_container_",
    ("oke", "compute"): "oci_containerengine",
    ("container_app", "compute"): "azurerm_container_app",
    ("registry", "compute"): "azurerm_container_registry google_artifact_registry docker_registry",
    ("app_service", "compute"): "azurerm_service_plan azurerm_linux_web_app azurerm_windows_web_app "
                                "azurerm_linux_function_app azurerm_windows_function_app",
    ("cloud_run", "compute"): "google_cloud_run",
    ("containers", "compute"): "docker_container docker_image docker_service",
    ("networks", "network"): "docker_network",
    ("volumes", "storage"): "docker_volume",
    ("rds", "database"): "aws_db aws_rds",
    ("dynamodb", "database"): "aws_dynamodb",
    ("elasticache", "database"): "aws_elasticache",
    ("postgresql", "database"): "azurerm_postgresql oci_psql",
    ("mssql", "database"): "azurerm_mssql",
    ("mysql", "database"): "azurerm_mysql oci_mysql",
    ("cosmosdb", "database"): "azurerm_cosmosdb",
    ("redis", "database"): "azurerm_redis azurerm_managed_redis google_redis oci_redis",
    ("cloud_sql", "database"): "google_sql",
    ("database", "database"): "oci_database",
    ("s3", "storage"): "aws_s3",
    ("efs", "storage"): "aws_efs",
    ("storage", "storage"): "azurerm_storage google_storage oci_objectstorage oci_file_storage",
    ("iam", "security"): "aws_iam azurerm_role azurerm_user_assigned_identity google_service_account "
                         "google_project_iam oci_identity",
    ("secrets", "security"): "aws_secretsmanager aws_ssm_parameter azurerm_key_vault "
                             "google_secret_manager oci_vault",
    ("kms", "security"): "aws_kms google_kms oci_kms",
    ("monitoring", "monitoring"): "aws_cloudwatch azurerm_monitor azurerm_log_analytics "
                                  "azurerm_application_insights google_monitoring google_logging "
                                  "oci_monitoring oci_logging",
    ("sns", "messaging"): "aws_sns",
    ("sqs", "messaging"): "aws_sqs",
    ("geral", "geral"): "aws_caller_identity aws_region aws_availability_zones aws_partition "
                      "azurerm_resource_group azurerm_client_config azurerm_subscription "
                      "google_project_service google_client_config",
}
RESERVED_FILES = set(FIXED.values()) | {"geral"}
PREFIXES = sorted(((prefix, names) for names, prefixes in GROUPS.items() for prefix in prefixes.split()),
                  key=lambda pair: -len(pair[0]))
HELPERS = ("random", "null", "time", "terraform", "local", "archive", "tls", "http", "external")


def classify(resource_type):
    """Devolve (servico, area) de um tipo, por exemplo aws_s3_bucket -> (s3, storage)."""
    for prefix, names in PREFIXES:
        if resource_type.startswith(prefix):
            return names
    provider, _, rest = resource_type.partition("_")
    if provider in HELPERS or not rest:
        return "geral", "geral"
    return rest.split("_")[0], "geral"


def target(item, by):
    if item.name in FIXED:
        return FIXED[item.name] + ".tf"
    if item.name == "module" and item.labels:
        label = item.labels[0]
        return (f"modulo_{label}" if label in RESERVED_FILES else label) + ".tf"
    if item.name in ("resource", "data", "ephemeral", "action") and item.labels:
        return classify(item.labels[0])[0 if by == "service" else 1] + ".tf"
    return "geral.tf"


def signature(texts):
    """O que nao pode mudar: cada bloco e cada linha nao vazia."""
    blocks = Counter(item.core for text in texts for item in parse(text))
    lines = Counter(line.rstrip() for text in texts for line in text.split("\n") if line.strip())
    return blocks, lines


def plan(folder, by):
    """Devolve (conteudo atual, conteudo novo, quebra de linha) por nome de arquivo."""
    old, new, newline = {}, {}, "\n"
    for path in tf_files(folder):
        text, newline = read(path)
        try:
            items = parse(text)
        except HclError as error:
            raise HclError(f"{path}: {error}") from None
        if not items:
            continue  # so comentarios: nao mexe
        if any(item.kind != "block" for item in items):
            raise HclError(f"{path}: argumento solto fora de um bloco")
        old[path.name] = text
        for item in items:
            new.setdefault(target(item, by), []).append(item)
    if "main.tf" in new and not any(item.name == "provider" for item in new["main.tf"]):
        new["terraform.tf"] = new.pop("main.tf")  # modulo: versoes, sem configurar provider
    for name in ("variables.tf", "outputs.tf"):
        new.get(name, []).sort(key=lambda item: item.labels)
    result = {name: "\n\n".join(item.chunk.strip("\n").rstrip() for item in items) + "\n"
              for name, items in new.items()}
    for name in result:
        if name not in old and (folder / name).exists():
            raise HclError(f"{folder / name}: ja existe e so tem comentarios; apague ou renomeie antes")
    if signature(old.values()) != signature(result.values()):
        raise HclError(f"{folder}: o resultado nao bate com o original, nada foi alterado")
    return old, result, newline


def main():
    parser = argparse.ArgumentParser(description="Separa blocos Terraform em um arquivo por recurso.")
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--by", choices=("service", "area"), default="service",
                        help="service: s3.tf, rds.tf (padrao); area: storage.tf, database.tf")
    parser.add_argument("--write", action="store_true", help="grava a mudanca (antes, faz uma copia)")
    opts = parser.parse_args()

    try:
        plans = []
        for folder in opts.folders:
            folder = folder.resolve()
            if not folder.is_dir() or not tf_files(folder):
                raise HclError(f"{folder}: nenhum arquivo .tf")
            plans.append((folder, *plan(folder, opts.by)))
    except (HclError, OSError, UnicodeDecodeError) as error:
        print(f"ERRO: {error}")
        return 1

    for folder, old, new, newline in plans:
        print(f"{folder}")
        changed = {name for name in old.keys() | new.keys() if old.get(name) != new.get(name)}
        for name in sorted(old.keys() | new.keys()):
            status = ("igual" if name not in changed else "novo" if name not in old
                      else "sai" if name not in new else "muda")
            count = len(parse(new[name])) if name in new else 0
            print(f"  {status:<6} {name}" + (f"  ({count} bloco{'s' if count != 1 else ''})" if count else ""))
        if opts.write and changed:
            backup = (Path.home() / ".cache" / "terraform-builder" / "backup"
                      / f"{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 10**6:06d}-{folder.name}")
            backup.mkdir(parents=True)
            for name in old:
                shutil.copy2(folder / name, backup / name)
            for name in sorted(changed & new.keys()):
                with open(folder / name, "w", encoding="utf-8", newline=newline) as handle:
                    handle.write(new[name])
            for name in changed - new.keys():
                (folder / name).unlink()
            print(f"  copia dos originais: {backup}")
    if not opts.write:
        print("\nNada foi alterado. Use --write para gravar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
