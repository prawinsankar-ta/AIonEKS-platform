#!/usr/bin/env python3
"""
AIonEKS Configuration Platform CLI
"""
import click
import json
import sys
from pathlib import Path

# Add platform to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@click.group()
def cli():
    """AIonEKS Configuration Platform CLI"""
    pass


@cli.command()
@click.argument('blueprint_id')
@click.option('--output', '-o', help='Output file path')
def export_config(blueprint_id, output):
    """Export blueprint configuration"""
    from services.blueprint_service import get_blueprint_registry
    
    registry = get_blueprint_registry()
    blueprint = registry.get_blueprint(blueprint_id)
    
    if not blueprint:
        click.echo(f"Blueprint {blueprint_id} not found", err=True)
        sys.exit(1)
    
    config = {
        "blueprint_id": blueprint_id,
        "parameters": {p.name: p.default for p in blueprint.parameters if p.default is not None}
    }
    
    if output:
        with open(output, 'w') as f:
            json.dump(config, f, indent=2)
        click.echo(f"Configuration exported to {output}")
    else:
        click.echo(json.dumps(config, indent=2))


@cli.command()
@click.argument('cluster_name')
def status(cluster_name):
    """Get cluster deployment status"""
    click.echo(f"Checking status for cluster: {cluster_name}")
    click.echo("Status check not yet implemented")


@cli.command()
@click.argument('workspace_path')
def terraform(workspace_path):
    """Access Terraform directly"""
    import subprocess
    import os
    
    terraform_dir = os.path.join(workspace_path, "terraform")
    if not os.path.exists(terraform_dir):
        click.echo(f"Terraform workspace not found: {terraform_dir}", err=True)
        sys.exit(1)
    
    # Pass through to terraform
    import sys
    cmd = ["terraform"] + sys.argv[2:]
    os.execvp("terraform", cmd)


if __name__ == '__main__':
    cli()

