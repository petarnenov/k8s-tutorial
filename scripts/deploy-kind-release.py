import base64
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory


REPO = "petarnenov/k8s-tutorial"
STATE = Path.home() / ".config/k8s-tutorial/registry"
CONTEXT = ["kubectl", "--context", "kind-lab", "-n", "default"]


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def output(*args):
    return run(*args, stdout=subprocess.PIPE).stdout.strip()


def deploy():
    tag = output("gh", "release", "view", "-R", REPO, "--json", "tagName", "--jq", ".tagName")
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise SystemExit(f"Unexpected release tag: {tag}")

    marker = STATE / "deployed-release"
    if marker.is_file() and marker.read_text().strip() == tag:
        return

    revision = output("gh", "api", f"repos/{REPO}/git/ref/tags/{tag}", "--jq", ".object.sha")
    image = f"localhost:5001/hello-server:{tag[1:]}"
    with TemporaryDirectory() as directory:
        workspace = Path(directory)
        run("gh", "release", "download", tag, "-R", REPO, "-D", directory,
            "-p", "hello-server.tar.gz", "-p", "deployment.yaml")
        run("docker", "load", "-i", str(workspace / "hello-server.tar.gz"))
        actual = output("docker", "image", "inspect", image, "--format",
                        '{{ index .Config.Labels "org.opencontainers.image.revision" }}')
        if actual != revision:
            raise SystemExit(f"The image revision does not match {tag}")

        docker_config = workspace / "docker"
        docker_config.mkdir(mode=0o700)
        token = (STATE / "token").read_text().strip()
        auth = base64.b64encode(f"publisher:{token}".encode()).decode()
        config = {"auths": {"localhost:5001": {"auth": auth}}}
        (docker_config / "config.json").write_text(json.dumps(config))
        docker_env = {
            **os.environ,
            "DOCKER_CONFIG": str(docker_config),
            "DOCKER_HOST": f"unix://{Path.home() / '.docker/run/docker.sock'}",
        }
        run("docker", "push", image, env=docker_env)
        run(*CONTEXT, "apply", "-f", str(workspace / "deployment.yaml"))
        run(*CONTEXT, "rollout", "status", "deployment/hello-server", "--timeout=180s")
        temporary_marker = marker.with_suffix(".tmp")
        temporary_marker.write_text(tag + "\n")
        os.replace(temporary_marker, marker)


if __name__ == "__main__":
    deploy()
