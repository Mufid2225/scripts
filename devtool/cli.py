import typer

from devtool.commands.project import project_app
from devtool.commands.network import network_app
from devtool.commands.git import git_app
from devtool.commands.files import files_app
from devtool.commands.env import env_app
from devtool.commands.web import web_app
from devtool.commands.agents import agents_app

app = typer.Typer(
    name="devtool",
    help="Personal developer CLI toolbox.",
    no_args_is_help=True,
)

app.add_typer(project_app, name="project", help="Project inspection tools.")
app.add_typer(network_app, name="network", help="Network diagnostic tools.")
app.add_typer(git_app, name="git", help="Git repository tools.")
app.add_typer(files_app, name="files", help="File inspection tools.")
app.add_typer(env_app, name="env", help="Environment configuration tools.")
app.add_typer(web_app, name="web", help="Web page inspection tools.")
app.add_typer(agents_app, name="agents", help="Agent CLI profiles (OpenCode, Claude Code).")