import click
import os
import subprocess
import sys
from pathlib import Path

@click.group()
def cli():
    """Cerberus API Gateway Commander."""
    pass

@cli.command()
def init():
    """Initialize the Cerberus Gateway configuration."""
    env_path = Path('.env')
    if not env_path.exists():
        click.echo("Creating default .env file...")
        with open(env_path, 'w') as f:
            f.write("GEMINI_API_KEY=\n")
            f.write("DATABASE_URL=postgresql://cerberus:cerberus_password@localhost:5432/cerberus_db\n")
            f.write("REDIS_URL=redis://localhost:6379/0\n")
        click.secho("✅ Initialization complete. Please update .env with your API keys.", fg='green')
    else:
        click.secho("⚠️  .env file already exists.", fg='yellow')

@cli.command()
@click.option('--host', default='127.0.0.1', help='Host to bind to.')
@click.option('--port', default=8000, help='Port to bind to.')
@click.option('--reload', is_flag=True, help='Enable auto-reload.')
def start(host, port, reload):
    """Start the Cerberus Gateway server."""
    click.echo(f"Starting Cerberus Gateway on {host}:{port}...")
    
    cmd = ["uvicorn", "app.main:app", "--host", host, "--port", str(port)]
    if reload:
        cmd.append("--reload")
        
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        click.echo("\nServer stopped.")

@cli.command()
def test():
    """Run the integration test suite."""
    click.echo("Running Cerberus test suite...")
    
    # Try pytest first, fallback to test_features.py
    try:
        subprocess.run(["pytest", "tests/"], check=True)
    except FileNotFoundError:
        # Pytest not installed or tests dir not found, run the custom integration script
        try:
            subprocess.run([sys.executable, "test_features.py"], check=True)
        except Exception as e:
            click.secho(f"Tests failed: {e}", fg='red')
            sys.exit(1)
    except subprocess.CalledProcessError:
        click.secho("Tests failed.", fg='red')
        sys.exit(1)
    click.secho("✅ All tests passed!", fg='green')

if __name__ == '__main__':
    cli()
