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

After a push to `main`, the tests run again. The release job creates a
`vMAJOR.MINOR.PATCH` Git tag, publishes the corresponding image to
`localhost:5001/hello-server`, and waits for the rollout in `kind-lab`.
The registry, Docker Desktop, and the `kind-lab` macOS runner must be
running on the same host. GitHub Actions uses `REGISTRY_TOKEN` to publish.
Kubernetes uses the `kind-registry-auth` Secret in the `default` namespace
to pull the image.

Run the same tests locally with `docker build --target test .`.
