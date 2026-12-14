# Kubernetes Hello Lab

A small Kubernetes training project with a Micronaut gateway, a Rust HTTP service, and a Java library published as a Maven artifact. The lab runs on kind and uses GitHub Actions for tests and releases.

## Architecture

```mermaid
flowchart LR
    Client["HTTP client"] --> Gateway["hello-gateway Service"]
    Gateway --> Api["Micronaut gateway · GET /api/hello"]
    Api --> Service["hello-server Service"]
    Service --> Rust["Rust hello-server · 3 replicas"]
    Library["request-id · Maven artifact"] -. build dependency .-> Api
```

The gateway proxies `GET /api/hello` to `hello-server:8080`. The response contains the serving Pod's hostname and current UTC time. The gateway preserves a valid `X-Request-ID` or generates a UUID, then returns that ID and passes it to Rust for logging. It returns HTTP 502 if the upstream is unavailable.

## Repository layout

| Path | Contents |
| --- | --- |
| [`apps/hello-gateway`](apps/hello-gateway/) | Micronaut REST gateway and its Dockerfile |
| [`apps/hello-server`](apps/hello-server/) | Rust HTTP server, Cargo project, and Dockerfile |
| [`libraries/request-id`](libraries/request-id/) | Java library published as `com.example.lab:request-id:1.0.0` |
| [`infra/kind`](infra/kind/) | kind configuration for the `lab` cluster |
| [`infra/kubernetes`](infra/kubernetes/) | Deployments and Services |
| [`infra/maven`](infra/maven/) | Reposilite Compose file and Maven authentication settings |
| [`examples`](examples/) | Standalone Pod and Maven library/consumer examples |
| [`scripts`](scripts/) | Integration test and local release deployment |
| [`.github/workflows/ci-release.yml`](.github/workflows/ci-release.yml) | PR checks and release workflow |

## Call the gateway

On a running lab, forward the gateway Service from one terminal.

```bash
kubectl --context kind-lab -n default port-forward service/hello-gateway 8082:8080
```

In another terminal, send a request and find the same ID in the backend logs.

```bash
curl -i -H 'X-Request-ID: lab-demo' http://localhost:8082/api/hello
kubectl --context kind-lab -n default logs \
  -l app.kubernetes.io/instance=hello-server-deployment --since=2m |
  grep -F 'request_id=lab-demo'
```

## Build and test locally

Use Docker, Maven, and JDK 21. Start the Maven repository on a fresh machine with a token supplied through `LAB_MAVEN_TOKEN`. On an existing lab, use its current token.

```bash
export LAB_MAVEN_TOKEN="$(openssl rand -hex 32)" # New Reposilite setup only
docker compose -f infra/maven/compose.yaml up -d
```

Once Reposilite is listening at `http://localhost:8081`, publish the library version once, then build the gateway against it. Maven reads `LAB_MAVEN_TOKEN` from the environment through `infra/maven/settings.xml`.

```bash
mvn -s infra/maven/settings.xml -f libraries/request-id/pom.xml deploy
mvn -s infra/maven/settings.xml -f apps/hello-gateway/pom.xml package
docker build --target test apps/hello-server
docker build -t hello-server:ci apps/hello-server
docker build -t hello-gateway:ci apps/hello-gateway
bash scripts/test-gateway.sh hello-server:ci hello-gateway:ci
```

## Releases and deployment

Opening or updating a PR to `main` validates the title, builds the gateway against a disposable authenticated Reposilite instance, and tests both containers together. Squash merges use the PR title to determine the version bump.

| PR title | Bump |
| --- | --- |
| `fix: correct the response` | Patch |
| `feat: add a route` | Minor |
| `feat(api)!: change the response format` | Major |

Other accepted Conventional Commit types bump the patch version. After merge, GitHub Actions reruns the tests and publishes both ARM64 images and the Kubernetes manifests in the same [GitHub release](https://github.com/petarnenov/k8s-tutorial/releases).

The kind configuration is at `infra/kind/cluster.yaml`. The existing Mac setup uses context `kind-lab`, a TLS-protected image registry at `localhost:5001`, and the `kind-registry-auth` image-pull Secret in `default`. A macOS launch agent invokes `scripts/deploy-kind-release.py` once a minute with access to Docker Desktop, `gh`, and `kubectl`. The script reads the registry token from `~/.config/k8s-tutorial/registry/token`, mirrors both images to the local registry, and waits for both rollouts. It can also be run manually on the configured host.

```bash
python3 scripts/deploy-kind-release.py
kubectl --context kind-lab -n default get deployments,services
```
