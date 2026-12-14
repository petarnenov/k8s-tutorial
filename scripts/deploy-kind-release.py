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
    release = json.loads(output("gh", "release", "view", "-R", REPO, "--json", "tagName,assets"))
    tag = release["tagName"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise SystemExit(f"Unexpected release tag: {tag}")

    marker = STATE / "deployed-release"
    if marker.is_file() and marker.read_text().strip() == tag:
        return

    revision = output("gh", "api", f"repos/{REPO}/git/ref/tags/{tag}", "--jq", ".object.sha")
    assets = {asset["name"] for asset in release["assets"]}
    archive = "hello-server.tar.gz"
    deployments = {"hello-server": "deployment.yaml"}
    manifests = ["deployment.yaml"]
    if "hello-images.tar.gz" in assets:
        archive = "hello-images.tar.gz"
        deployments["hello-gateway"] = "gateway-deployment.yaml"
        manifests.extend(["gateway-deployment.yaml", "hello-services.yaml"])
    images = [f"localhost:5001/{name}:{tag[1:]}" for name in deployments]

    with TemporaryDirectory() as directory:
        workspace = Path(directory)
        patterns = [part for asset in (archive, *manifests) for part in ("-p", asset)]
        run("gh", "release", "download", tag, "-R", REPO, "-D", directory, *patterns)
        run("docker", "load", "-i", str(workspace / archive))
        for image in images:
            actual = output("docker", "image", "inspect", image, "--format",
                            '{{ index .Config.Labels "org.opencontainers.image.revision" }}')
            if actual != revision:
                raise SystemExit(f"{image} does not match {tag}")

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
        for image in images:
            run("docker", "push", image, env=docker_env)
        if "hello-services.yaml" in manifests:
            run(*CONTEXT, "apply", "-f", str(workspace / "hello-services.yaml"))
        for name, manifest in deployments.items():
            run(*CONTEXT, "apply", "-f", str(workspace / manifest))
            run(*CONTEXT, "rollout", "status", f"deployment/{name}", "--timeout=180s")
        temporary_marker = marker.with_suffix(".tmp")
        temporary_marker.write_text(tag + "\n")
        os.replace(temporary_marker, marker)


if __name__ == "__main__":
    deploy()
