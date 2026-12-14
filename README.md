# Hello services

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

The Micronaut gateway serves `GET /api/hello` and forwards the Rust
`hello-server` response through its Kubernetes Service. Its Maven dependency
`com.example.lab:request-id:1.0.0` preserves valid `X-Request-ID` values
or generates a UUID. The gateway returns the ID to the caller, and the
upstream logs the same ID. The gateway returns HTTP 502 if the upstream is
unavailable.

PR checks build the gateway against a disposable authenticated Reposilite
repository and exercise the two containers together. After a push to
`main`, GitHub-hosted runners rerun the tests, create a
`vMAJOR.MINOR.PATCH` Git tag, and attach both ARM64 Docker images and
the Kubernetes manifests to a GitHub release.

On the machine running Docker Desktop and `kind-lab`, a launch agent calls
`python3 scripts/deploy-kind-release.py` once a minute. It downloads the
latest release, publishes both images to the local authenticated registry,
and waits for both Kubernetes rollouts. The registry token stays on that machine
in `~/.config/k8s-tutorial/registry/token`. Kubernetes pulls the image with
the `kind-registry-auth` Secret in `default`.

To call the gateway from the Mac, run the port forward in one terminal and
the request in another:

```bash
kubectl --context kind-lab -n default port-forward service/hello-gateway 8082:8080
curl -i -H 'X-Request-ID: lab-demo' http://localhost:8082/api/hello
```
