---
url: https://modal.com/docs/guide/project-structure
retrieved: 2026-12-29
command: http-keyless scrape https://modal.com/docs/guide/project-structure
statusCode: 200
transport: http-keyless
completeness: full
title: Project structure | Modal Docs
---
[Guide](/docs/guide/intro) [Introduction to Modal](/docs/guide/intro)[Getting started](/docs/guide/getting-started) [Functions](/docs/guide/functions) [Functions](/docs/guide/functions)[Invocation methods](/docs/guide/function-invocation-methods)[Function lookups](/docs/guide/trigger-deployed-functions)[Container lifecycle management](/docs/guide/lifecycle-functions)[Parametrized Functions](/docs/guide/parametrized-functions)[Dynamic configuration](/docs/guide/dynamic-function-config) [Sandboxes](/docs/guide/sandboxes) [Sandboxes](/docs/guide/sandboxes)[Lifecycle](/docs/guide/sandbox-lifecycle)[Running commands](/docs/guide/sandbox-spawn)[Scale](/docs/guide/sandbox-scale)[Persistence](/docs/guide/sandbox-persistence)[Snapshots](/docs/guide/sandbox-snapshots)[File Access](/docs/guide/sandbox-files)[Sandbox Networking](/docs/guide/sandbox-networking)[Outbound Policies](/docs/guide/outbound-policies)[Security and Isolation](/docs/guide/sandbox-security-and-isolation)[Runtime and Platform](/docs/guide/runtime-and-platform)[Windows Sandboxes Beta](/docs/guide/sandbox-windows)[Pricing and resources](/docs/guide/sandbox-resources)[Sidecars Beta](/docs/guide/sandbox-sidecars) [Model APIs](/docs/guide/model-apis) [Model APIs](/docs/guide/model-apis)[Models and pricing](/docs/guide/model-api-pricing)[Agent integrations](/docs/guide/endpoint-integrations) [Endpoints](/docs/guide/endpoints) [Endpoints](/docs/guide/endpoints)[Supported models](/docs/guide/supported-models)[Candidates](/docs/guide/endpoint-candidates) [Training](/docs/guide/training-quickstart) [Quickstart](/docs/guide/training-quickstart)[Tinker-compatible API Beta](/docs/guide/spindle)[Multi-node training](/docs/guide/multi-node-training) [Images](/docs/guide/images) [Defining Images](/docs/guide/images)[Using existing container images](/docs/guide/existing-images)[Named images](/docs/guide/named-images) [GPUs and other resources](/docs/guide/gpu) [GPU acceleration](/docs/guide/gpu)[Using CUDA on Modal](/docs/guide/cuda)[Configuring CPU, memory, and disk](/docs/guide/resources) [Scaling out](/docs/guide/scale) [Scaling out](/docs/guide/scale)[Input concurrency](/docs/guide/concurrent-inputs)[Batch processing](/docs/guide/batch-processing)[Job queues](/docs/guide/job-queue)[Dynamic batching](/docs/guide/dynamic-batching)[Multi-node Clusters](/docs/guide/multi-node-clusters) [Deployment](/docs/guide/apps) [Apps, Functions, and entrypoints](/docs/guide/apps)[Managing deployments](/docs/guide/managing-deployments)[Continuous deployment](/docs/guide/continuous-deployment)[Scheduled Functions](/docs/guide/cron)[Observability](/docs/guide/programmatic-observability) [HTTP Applications](/docs/guide/servers) [Servers](/docs/guide/servers)[Sticky Sessions](/docs/guide/sticky-sessions)[Web Functions](/docs/guide/webhooks)[Streaming endpoints](/docs/guide/streaming-endpoints)[Web Function URLs](/docs/guide/webhook-urls)[Request timeouts](/docs/guide/webhook-timeouts)[Proxy Tokens](/docs/guide/webhook-proxy-auth) [Networking](/docs/guide/tunnels) [Tunnels](/docs/guide/tunnels)[Proxies Beta](/docs/guide/proxy-ips)[Cluster networking](/docs/guide/private-networking) [Data sharing and storage](/docs/guide/local-data) [Passing local data](/docs/guide/local-data)[Volumes](/docs/guide/volumes)[Storing model weights](/docs/guide/model-weights)[Cloud bucket mounts](/docs/guide/cloud-bucket-mounts)[Dicts](/docs/guide/dicts)[Queues](/docs/guide/queues)[Dataset ingestion](/docs/guide/dataset-ingestion) [Secrets and environment variables](/docs/guide/secrets) [Secrets](/docs/guide/secrets)[Environment variables](/docs/guide/environment_variables) [Performance](/docs/guide/cold-start) [Cold start performance](/docs/guide/cold-start)[Memory Snapshots](/docs/guide/memory-snapshots)[High-performance LLM inference](/docs/guide/high-performance-llm-inference) [Reliability and robustness](/docs/guide/retries) [Failures and retries](/docs/guide/retries)[Preemption](/docs/guide/preemption)[Timeouts](/docs/guide/timeouts)[GPU health](/docs/guide/gpu-health)[Troubleshooting](/docs/guide/troubleshooting) [Security and privacy](/docs/guide/security) [Security and privacy](/docs/guide/security)[Data residency](/docs/guide/data-residency)[Customer-supplied encryption keys Beta](/docs/guide/customer-supplied-encryption-keys)[Audit logs](/docs/guide/audit-logs) [Integrations](/docs/guide/oidc-integration) [Using OIDC to authenticate to external services](/docs/guide/oidc-integration)[Using OIDC to authenticate to Modal Beta](/docs/guide/oidc-trusts)[Connecting Modal to your Datadog account](/docs/guide/datadog-integration)[Connecting Modal to your OpenTelemetry provider](/docs/guide/otel-integration)[OAuth Clients Beta](/docs/guide/oauth-clients)[Slack notifications](/docs/guide/slack-notifications) [Workspace & account settings](/docs/guide/workspaces) [Workspaces](/docs/guide/workspaces)[Environments](/docs/guide/environments)[Service users](/docs/guide/service-users)[User groups](/docs/guide/user-groups)[Role-Based Access Control (RBAC)](/docs/guide/rbac)[Workspace Roles](/docs/guide/workspace-roles)[Billing](/docs/guide/billing)[Network egress billing](/docs/guide/network-egress-billing)[Budgets](/docs/guide/budgets)[Your Account](/docs/guide/account) [Identity and provisioning](/docs/guide/domain-verification) [Domain verification](/docs/guide/domain-verification)[Okta SSO](/docs/guide/okta-sso)[Microsoft Entra SSO](/docs/guide/entra-sso)[Google Workspace SSO](/docs/guide/google-sso)[Custom SAML SSO](/docs/guide/saml-sso)[SCIM Integration](/docs/guide/scim) [Other topics](/docs/guide/feature-maturity) [Feature maturity](/docs/guide/feature-maturity)[Restricted Functions](/docs/guide/restricted-access)[JavaScript/Go SDKs Beta](/docs/guide/sdk-javascript-go)[Modal 1.0 migration guide](/docs/guide/modal-1-0-migration)[File and project structure](/docs/guide/project-structure)[Developing and debugging](/docs/guide/developing-debugging)[Jupyter notebooks](/docs/guide/jupyter-notebooks)[Asynchronous API usage](/docs/guide/async)[Global variables](/docs/guide/global-variables)[Region selection](/docs/guide/region-selection)[Localized placement](/docs/guide/localized)[GPU Metrics](/docs/guide/gpu-metrics)[Search syntax](/docs/guide/log-search-syntax)



 Copy page



# Project structure



## Apps spanning multiple files

 When your project spans multiple files, more care is required to package the
full structure for running or deploying on Modal.

 There are two main considerations: (1) ensuring that all of your Functions get
registered to the App, and (2) ensuring that any local dependencies get included
in the Modal container.

 Say that you have a simple project that’s distributed across three files:

 ` src/
├── app.py # Defines the `modal.App` as a variable named `app`
├── llm.py # Imports `app` and decorates some functions
└── web.py # Imports `app` and decorates other functions `





 With this structure, if you deploy using `modal deploy src/app.py`, Modal won’t
discover the Functions defined in the other two modules, because they never get
imported.

 If you instead run `modal deploy src/llm.py`, Modal will deploy the App with
just the Functions defined in that module.

 One option would be to ensure that one module in the project transitively
imports all of the other modules and to point the `modal deploy` CLI at it, but
this approach can lead to an awkward project structure.



### Defining your project as a Python package

 A better approach would be to define your project as a Python *package* and to
use the Modal CLI’s “module mode” invocation pattern.

 In Python, a package is a directory containing an `__init__.py` file (and
usually some other Python modules). If you have a `src/__init__.py` that
imports all of the member modules, it will ensure that any decorated Functions
contained within them get registered to the App:

 ` # Contents of __init__.py
import .app
import .llm
import .web `





 *Important: use relative* imports (`import .app`) between member modules.

 Unfortunately, it’s not enough just to set this up and make your deploy command `modal deploy src/app.py`. Instead, you need to invoke Modal in *module mode*: `modal deploy -m src.app`. Note the use of the `-m` flag and the module path
(`src.app` instead of `src/app.py`). Akin to `python -m ...`, this incantation
treats the target as a package rather than just a single script.



### App composition

 As your project grows in scope, it may become helpful to organize it into
multiple component Apps, rather than having the project defined as one large
monolith. That way, as you iterate during development, you can target a specific
component, which will build faster and avoid any conflicts with concurrent work
on other parts of the project.

 Projects set up this way can still be deployed as one unit by using `App.include`.
Say our project from above defines separate Apps in `llm.py` and `web.py` and then
adds a new `deploy.py` file:

 ` # Contents of deploy.py
import modal

from .llm import llm_app
from .web import web_app

app = modal.App("full-app").include(llm_app).include(web_app) `





 This lets you run `modal deploy -m src.deploy` to package everything in one
step.

 **Note:** Since the multi-file App still has a single namespace for all
Functions, it’s important to name your Modal Functions uniquely across the
project even when splitting it up across files: otherwise you risk some
Functions “shadowing” others with the same name.



## Including local dependencies

 Another factor to consider is whether Modal will package all of the local
dependencies that your App requires.

 Even if your Modal App itself can be contained to a single file, any local
modules that file imports (like, say, a `helpers.py`) also need to be available
in the Modal container.

 By default, Modal will automatically include the module or package where a
Function is defined in all containers that run that Function. So if the project
is set up as a package and the helper modules are part of that package, you
should be all set. If you’re not using a package setup, or if the local
dependencies are external to your project’s package, you’ll need to explicitly
include them in the Image, i.e. with `modal.Image.add_local_python_source`.

 **Note:** This behavior changed in Modal 1.0. Previously, Modal would
“automount” any local dependencies that were imported by your App source into a
container. This was changed to be more selective to avoid unnecessary inclusion
of large local packages.





 [Project structure](#project-structure) [Apps spanning multiple files](#apps-spanning-multiple-files) [Defining your project as a Python package](#defining-your-project-as-a-python-package) [App composition](#app-composition) [Including local dependencies](#including-local-dependencies)
