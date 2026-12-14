# hello-server

Pull requests to `main` run the Docker test stage and check the PR title.
Repository squash merges use the PR title as the commit subject.

| PR title | Release bump |
|---|---|
| `fix: return the correct time` | Patch |
| `feat: add a health endpoint` | Minor |
| `feat(api)!: change the response format` | Major |

Other supported Conventional Commit types bump the patch version. The
strongest change since the previous tag wins when one release covers
multiple commits. Versioning starts from `1.0.1`, corresponding to the
image previously published as `1.01`.

After a push to `main`, GitHub-hosted runners run the tests again, create a
`vMAJOR.MINOR.PATCH` Git tag, and attach the ARM64 Docker image and
Deployment manifest to an official GitHub release.

On the machine running Docker Desktop and `kind-lab`, a launch agent calls
`python3 scripts/deploy-kind-release.py` once a minute. It downloads the
latest release, publishes the image to the local authenticated registry, and
waits for the Kubernetes rollout. The registry token stays on that machine
in `~/.config/k8s-tutorial/registry/token`. Kubernetes pulls the image with
the `kind-registry-auth` Secret in `default`.

Run the same tests locally with `docker build --target test .`.
