"""Resources declared in each project's .tf files, with the official cloud icons. Stdlib only."""
import base64, os, re, time, urllib.request, zipfile

ICONS = os.path.join(os.path.expanduser('~'), '.claude', 'board-icons')
# The vendors' own packs (not committed to the repository: their terms cover use in diagrams, not redistribution).
# shortcut: versioned URLs, update them when a vendor publishes a new pack.
PACKS = {
    'aws': 'https://d1.awsstatic.com/onedam/marketing-channels/website/public/shared/architecture-icon-release/Icon-package_07312026.5846e92413caa21490223536cc97f1269e44fa92.zip',
    'azure': 'https://arch-center.azureedge.net/icons/Azure_Public_Service_Icons_V25.zip',
    'gcp': 'https://services.google.com/fh/files/misc/google-cloud-legacy-icons.zip',
}
# Terraform type prefix (without the provider) = icon name in the pack. The longest prefix wins.
NAMES = {
    'aws': '''s3=Amazon-Simple-Storage-Service vpc=Amazon-Virtual-Private-Cloud subnet=Amazon-Virtual-Private-Cloud
      route_table=Amazon-VPC_Router internet_gateway=Amazon-VPC_Internet-Gateway
      nat_gateway=Amazon-VPC_NAT-Gateway vpc_endpoint=Amazon-VPC_Endpoints eip=Amazon-EC2_Elastic-IP-Address
      instance=Amazon-EC2 launch_template=Amazon-EC2 autoscaling=Amazon-EC2-Auto-Scaling lambda=AWS-Lambda
      db_=Amazon-RDS rds=Amazon-Aurora dynamodb=Amazon-DynamoDB elasticache=Amazon-ElastiCache ecs=Amazon-Elastic-Container-Service
      eks=Amazon-Elastic-Kubernetes-Service ecr=Amazon-Elastic-Container-Registry lb=Elastic-Load-Balancing
      alb=Elastic-Load-Balancing elb=Elastic-Load-Balancing cloudfront=Amazon-CloudFront route53=Amazon-Route-53
      api_gateway=Amazon-API-Gateway apigatewayv2=Amazon-API-Gateway sqs=Amazon-Simple-Queue-Service
      sns=Amazon-Simple-Notification-Service iam=AWS-Identity-and-Access-Management kms=AWS-Key-Management-Service
      secretsmanager=AWS-Secrets-Manager cloudwatch=Amazon-CloudWatch efs=Amazon-EFS ebs=Amazon-Elastic-Block-Store
      wafv2=AWS-WAF acm=AWS-Certificate-Manager cognito=Amazon-Cognito sfn=AWS-Step-Functions kinesis=Amazon-Kinesis
      cloudtrail=AWS-CloudTrail ssm=AWS-Systems-Manager backup=AWS-Backup''',
    'azurerm': '''resource_group=Resource-Groups storage_account=Storage-Accounts storage_container=Storage-Container
      virtual_network=Virtual-Networks virtual_network_gateway=Virtual-Network-Gateways
      mssql_managed_instance=SQL-Managed-Instance virtual_machine_scale_set=VM-Scale-Sets subnet=Subnet network_security=Network-Security-Groups network_interface=Network-Interfaces
      public_ip=Public-IP-Addresses lb=Load-Balancers application_gateway=Application-Gateways nat_gateway=NAT
      private_endpoint=Private-Endpoints private_dns=DNS-Zones dns_=DNS-Zones firewall=Firewalls bastion=Bastions
      virtual_machine=Virtual-Machine linux_virtual_machine=Virtual-Machine windows_virtual_machine=Virtual-Machine
      linux_virtual_machine_scale_set=VM-Scale-Sets windows_virtual_machine_scale_set=VM-Scale-Sets managed_disk=Disks
      kubernetes=Kubernetes-Services container_registry=Container-Registries container_group=Container-Instances
      container_app=Worker-Container-App container_app_environment=Container-Apps-Environments service_plan=App-Service-Plans
      linux_web_app=App-Services windows_web_app=App-Services linux_function_app=Function-Apps windows_function_app=Function-Apps
      key_vault=Key-Vaults user_assigned_identity=Managed-Identities log_analytics=Log-Analytics-Workspaces
      application_insights=Application-Insights monitor=Monitor mssql=SQL-Database mssql_server=SQL-Server
      postgresql=Azure-Database-PostgreSQL-Server mysql=Azure-Database-MySQL-Server cosmosdb=Azure-Cosmos-DB
      redis=Cache-Redis servicebus=Azure-Service-Bus eventhub=Event-Hubs eventgrid=Event-Grid-Topics
      api_management=API-Management-Services cdn_frontdoor=Front-Door-and-CDN-Profiles data_factory=Data-Factories
      recovery_services=Recovery-Services-Vaults''',
    'google': '''storage=cloud_storage compute_instance=compute_engine compute_network=virtual_private_cloud
      compute_subnetwork=virtual_private_cloud compute_firewall=cloud_firewall_rules compute_router=cloud_router
      compute_router_nat=cloud_nat compute_address=cloud_external_ip_addresses compute_disk=persistent_disk
      compute_forwarding_rule=cloud_load_balancing compute_backend=cloud_load_balancing compute_url_map=cloud_load_balancing
      compute_security_policy=cloud_armor container=google_kubernetes_engine sql=cloud_sql spanner=cloud_spanner
      bigquery=bigquery bigtable=bigtable pubsub=pubsub cloud_run=cloud_run cloudfunctions=cloud_functions
      service_account=identity_and_access_management project_iam=identity_and_access_management secret_manager=secret_manager
      kms=key_management_service dns=cloud_dns artifact_registry=artifact_registry firestore=firestore redis=memorystore
      monitoring=cloud_monitoring logging=cloud_logging cloudbuild=cloud_build cloud_scheduler=cloud_scheduler
      cloud_tasks=cloud_tasks filestore=filestore dataflow=dataflow dataproc=dataproc''',
}
NAMES = {p: dict(x.split('=') for x in s.split()) for p, s in NAMES.items()}
MEMBER = {'aws': r'/48/Arch_{0}_48\.svg$|/Res_{0}_48\.svg$', 'azure': r'-icon-service-{0}\.svg$', 'gcp': r'^{0}/{0}\.svg$'}
BLOCK = re.compile(r'^([a-z_]+)(?:[ \t]+"([^"\n]+)")?(?:[ \t]+"([^"\n]+)")?[ \t]*\{', re.M)


def download():
    os.makedirs(ICONS, exist_ok=True)
    for name, url in PACKS.items():
        urllib.request.urlretrieve(url, os.path.join(ICONS, name + '.zip.part'))
        os.replace(os.path.join(ICONS, name + '.zip.part'), os.path.join(ICONS, name + '.zip'))
        print('ok', name, url)


def icon_key(kind):
    """'aws_s3_bucket' -> 'aws/Amazon-Simple-Storage-Service'; None when there is no icon for the type."""
    provider, _, rest = kind.partition('_')
    names = NAMES.get(provider, {})
    best = max((p for p in names if rest.startswith(p)), key=len, default=None)
    pack = {'aws': 'aws', 'azurerm': 'azure', 'google': 'gcp'}.get(provider)
    return f'{pack}/{names[best]}' if best else None


_icons, _scans = {}, {}  # the server polls every 3s


def icon_data(key):
    if key in _icons: return _icons[key]
    pack, name = key.split('/')
    try:
        with zipfile.ZipFile(os.path.join(ICONS, pack + '.zip')) as z:
            pattern = re.compile(MEMBER[pack].format(re.escape(name)))
            member = next((m for m in z.namelist() if '__MACOSX' not in m and pattern.search(m)), None)
            if not member: return None
            _icons[key] = 'data:image/svg+xml;base64,' + base64.b64encode(z.read(member)).decode()
            return _icons[key]
    except (OSError, zipfile.BadZipFile):
        return None


def parse(text):
    """[(id, type, name, body)] of the resource and module blocks. A body runs to the next top-level block."""
    text = re.sub(r'(?m)^\s*(#|//).*$|^\s*/\*[\s\S]*?\*/', '', text)
    heads = list(BLOCK.finditer(text))
    out = []
    for i, m in enumerate(heads):
        body = text[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        word, a, b = m.groups()
        if word == 'resource' and a and b: out.append((f'{a}.{b}', a, b, body))
        elif word == 'module' and a: out.append((f'module.{a}', 'module', a, body))
    return out


def scan(cwd):
    """{folder: [(id, type, name, body)]} of the .tf files under cwd."""
    root = os.path.abspath(cwd)
    # The home folder or a drive root is not a project: walking it would be slow and mix everything.
    if root in (os.path.expanduser('~'), os.path.dirname(root)) or not os.path.isdir(root): return {}
    found, seen = {}, 0
    for base, dirs, files in os.walk(root):
        rel = os.path.relpath(base, root).replace('\\', '/')
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d != 'node_modules') if rel.count('/') < 3 else []
        for f in sorted(files):
            if not f.endswith('.tf') or seen >= 200: continue
            seen += 1
            try:
                with open(os.path.join(base, f), encoding='utf-8-sig', errors='replace') as fh: blocks = parse(fh.read(1_000_000))
            except OSError: continue
            if blocks: found.setdefault('' if rel == '.' else rel, []).extend(blocks)
    return found


def scan_cached(cwd):
    at, found = _scans.get(cwd, (0, None))
    if time.time() - at > 30: _scans[cwd] = (time.time(), found := scan(cwd))
    return found


def graph(blocks):
    """Nodes of one folder, each with the ids it refers to."""
    ids = [b[0] for b in blocks]
    return [{'id': i, 'type': t, 'name': n, 'icon': icon_key(t),
             'uses': [o for o in ids if o != i and re.search(r'(?<![\w.])' + re.escape(o) + r'(?![\w-])', body)]}
            for i, t, n, body in blocks]


def add(data):
    """Adds resources (per project) and the used icons to the board data; removes the folder paths."""
    keys = set()
    for p in data['projects'].values():
        folders = {}
        for cwd in p.pop('cwds', []):
            for folder, blocks in scan_cached(cwd).items():
                folders.setdefault(folder, {}).update({b[0]: b for b in blocks})
        p['resources'] = [{'folder': f, 'nodes': graph(list(b.values()))} for f, b in sorted(folders.items())]
        keys |= {n['icon'] for f in p['resources'] for n in f['nodes'] if n['icon']}
    data['icons'] = {k: d for k in keys if (d := icon_data(k))}
    data['noicons'] = [n for n in PACKS if not os.path.exists(os.path.join(ICONS, n + '.zip'))]
    return data


if __name__ == '__main__':  # self-check
    b = parse('resource "aws_vpc" "main" {\n}\n# resource "x" "off" {\nresource "aws_subnet" "a" {\n  vpc_id = aws_vpc.main.id\n}\nmodule "db" {\n  subnet = "${aws_subnet.a.id}"\n}\ndata "aws_ami" "x" {\n  v = aws_vpc.main.id\n}\n')
    g = {n['id']: n for n in graph(b)}
    assert list(g) == ['aws_vpc.main', 'aws_subnet.a', 'module.db']
    assert g['aws_subnet.a']['uses'] == ['aws_vpc.main'] and g['module.db']['uses'] == ['aws_subnet.a']
    assert icon_key('azurerm_storage_account') == 'azure/Storage-Accounts'
    assert icon_key('google_compute_router_nat') == 'gcp/cloud_nat'
    assert icon_key('random_id') is None and icon_key('module') is None
    missing = [f'{pack}/{n}' for prov, pack in (('aws', 'aws'), ('azurerm', 'azure'), ('google', 'gcp'))
               if os.path.exists(os.path.join(ICONS, pack + '.zip')) for n in NAMES[prov].values() if not icon_data(f'{pack}/{n}')]
    assert not missing, f'names not in the packs: {missing}'
    print('ok')
