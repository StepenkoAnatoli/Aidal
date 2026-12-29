---
url: https://modal.com/docs/guide/images
retrieved: 2026-12-29
command: http-keyless scrape https://modal.com/docs/guide/images
statusCode: 200
transport: http-keyless
completeness: full
title: Images | Modal Docs
---
[Guide](/docs/guide/intro) [Introduction to Modal](/docs/guide/intro)[Getting started](/docs/guide/getting-started) [Functions](/docs/guide/functions) [Functions](/docs/guide/functions)[Invocation methods](/docs/guide/function-invocation-methods)[Function lookups](/docs/guide/trigger-deployed-functions)[Container lifecycle management](/docs/guide/lifecycle-functions)[Parametrized Functions](/docs/guide/parametrized-functions)[Dynamic configuration](/docs/guide/dynamic-function-config) [Sandboxes](/docs/guide/sandboxes) [Sandboxes](/docs/guide/sandboxes)[Lifecycle](/docs/guide/sandbox-lifecycle)[Running commands](/docs/guide/sandbox-spawn)[Scale](/docs/guide/sandbox-scale)[Persistence](/docs/guide/sandbox-persistence)[Snapshots](/docs/guide/sandbox-snapshots)[File Access](/docs/guide/sandbox-files)[Sandbox Networking](/docs/guide/sandbox-networking)[Outbound Policies](/docs/guide/outbound-policies)[Security and Isolation](/docs/guide/sandbox-security-and-isolation)[Runtime and Platform](/docs/guide/runtime-and-platform)[Windows Sandboxes Beta](/docs/guide/sandbox-windows)[Pricing and resources](/docs/guide/sandbox-resources)[Sidecars Beta](/docs/guide/sandbox-sidecars) [Model APIs](/docs/guide/model-apis) [Model APIs](/docs/guide/model-apis)[Models and pricing](/docs/guide/model-api-pricing)[Agent integrations](/docs/guide/endpoint-integrations) [Endpoints](/docs/guide/endpoints) [Endpoints](/docs/guide/endpoints)[Supported models](/docs/guide/supported-models)[Candidates](/docs/guide/endpoint-candidates) [Training](/docs/guide/training-quickstart) [Quickstart](/docs/guide/training-quickstart)[Tinker-compatible API Beta](/docs/guide/spindle)[Multi-node training](/docs/guide/multi-node-training) [Images](/docs/guide/images) [Defining Images](/docs/guide/images)[Using existing container images](/docs/guide/existing-images)[Named images](/docs/guide/named-images) [GPUs and other resources](/docs/guide/gpu) [GPU acceleration](/docs/guide/gpu)[Using CUDA on Modal](/docs/guide/cuda)[Configuring CPU, memory, and disk](/docs/guide/resources) [Scaling out](/docs/guide/scale) [Scaling out](/docs/guide/scale)[Input concurrency](/docs/guide/concurrent-inputs)[Batch processing](/docs/guide/batch-processing)[Job queues](/docs/guide/job-queue)[Dynamic batching](/docs/guide/dynamic-batching)[Multi-node Clusters](/docs/guide/multi-node-clusters) [Deployment](/docs/guide/apps) [Apps, Functions, and entrypoints](/docs/guide/apps)[Managing deployments](/docs/guide/managing-deployments)[Continuous deployment](/docs/guide/continuous-deployment)[Scheduled Functions](/docs/guide/cron)[Observability](/docs/guide/programmatic-observability) [HTTP Applications](/docs/guide/servers) [Servers](/docs/guide/servers)[Sticky Sessions](/docs/guide/sticky-sessions)[Web Functions](/docs/guide/webhooks)[Streaming endpoints](/docs/guide/streaming-endpoints)[Web Function URLs](/docs/guide/webhook-urls)[Request timeouts](/docs/guide/webhook-timeouts)[Proxy Tokens](/docs/guide/webhook-proxy-auth) [Networking](/docs/guide/tunnels) [Tunnels](/docs/guide/tunnels)[Proxies Beta](/docs/guide/proxy-ips)[Cluster networking](/docs/guide/private-networking) [Data sharing and storage](/docs/guide/local-data) [Passing local data](/docs/guide/local-data)[Volumes](/docs/guide/volumes)[Storing model weights](/docs/guide/model-weights)[Cloud bucket mounts](/docs/guide/cloud-bucket-mounts)[Dicts](/docs/guide/dicts)[Queues](/docs/guide/queues)[Dataset ingestion](/docs/guide/dataset-ingestion) [Secrets and environment variables](/docs/guide/secrets) [Secrets](/docs/guide/secrets)[Environment variables](/docs/guide/environment_variables) [Performance](/docs/guide/cold-start) [Cold start performance](/docs/guide/cold-start)[Memory Snapshots](/docs/guide/memory-snapshots)[High-performance LLM inference](/docs/guide/high-performance-llm-inference) [Reliability and robustness](/docs/guide/retries) [Failures and retries](/docs/guide/retries)[Preemption](/docs/guide/preemption)[Timeouts](/docs/guide/timeouts)[GPU health](/docs/guide/gpu-health)[Troubleshooting](/docs/guide/troubleshooting) [Security and privacy](/docs/guide/security) [Security and privacy](/docs/guide/security)[Data residency](/docs/guide/data-residency)[Customer-supplied encryption keys Beta](/docs/guide/customer-supplied-encryption-keys)[Audit logs](/docs/guide/audit-logs) [Integrations](/docs/guide/oidc-integration) [Using OIDC to authenticate to external services](/docs/guide/oidc-integration)[Using OIDC to authenticate to Modal Beta](/docs/guide/oidc-trusts)[Connecting Modal to your Datadog account](/docs/guide/datadog-integration)[Connecting Modal to your OpenTelemetry provider](/docs/guide/otel-integration)[OAuth Clients Beta](/docs/guide/oauth-clients)[Slack notifications](/docs/guide/slack-notifications) [Workspace & account settings](/docs/guide/workspaces) [Workspaces](/docs/guide/workspaces)[Environments](/docs/guide/environments)[Service users](/docs/guide/service-users)[User groups](/docs/guide/user-groups)[Role-Based Access Control (RBAC)](/docs/guide/rbac)[Workspace Roles](/docs/guide/workspace-roles)[Billing](/docs/guide/billing)[Network egress billing](/docs/guide/network-egress-billing)[Budgets](/docs/guide/budgets)[Your Account](/docs/guide/account) [Identity and provisioning](/docs/guide/domain-verification) [Domain verification](/docs/guide/domain-verification)[Okta SSO](/docs/guide/okta-sso)[Microsoft Entra SSO](/docs/guide/entra-sso)[Google Workspace SSO](/docs/guide/google-sso)[Custom SAML SSO](/docs/guide/saml-sso)[SCIM Integration](/docs/guide/scim) [Other topics](/docs/guide/feature-maturity) [Feature maturity](/docs/guide/feature-maturity)[Restricted Functions](/docs/guide/restricted-access)[JavaScript/Go SDKs Beta](/docs/guide/sdk-javascript-go)[Modal 1.0 migration guide](/docs/guide/modal-1-0-migration)[File and project structure](/docs/guide/project-structure)[Developing and debugging](/docs/guide/developing-debugging)[Jupyter notebooks](/docs/guide/jupyter-notebooks)[Asynchronous API usage](/docs/guide/async)[Global variables](/docs/guide/global-variables)[Region selection](/docs/guide/region-selection)[Localized placement](/docs/guide/localized)[GPU Metrics](/docs/guide/gpu-metrics)[Search syntax](/docs/guide/log-search-syntax)



 Copy page



# Images

 This guide walks you through how to define a Modal Image, the environment your Modal code runs in.

 The typical flow for defining an Image in Modal is [method chaining](https://jugad2.blogspot.com/2016/02/examples-of-method-chaining-in-python.html) starting from a base Image, like this:

 ` image = (
 modal.Image.debian_slim(python_version="3.13")
 .apt_install("git")
 .uv_pip_install("torch<3")
 .env({"HALT_AND_CATCH_FIRE": "0"})
 .run_commands("git clone https://github.com/modal-labs/agi && echo 'ready to go!'")
) `





 If you have your own container image definitions, like a Dockerfile or a registry link, you can use those too!
See [this guide](/docs/guide/existing-images) .

 This page is a high-level guide to using Modal Images.
For reference documentation on the `modal.Image` object, see [this page](/docs/sdk/py/latest/Image) .



## What are Images?

 An *image* is a stored “snapshot” of filesystem state that Modal uses to start
the environment your code runs in. Producing an Image is called *building* it.

 By default, Modal Functions and Sandboxes run in a [Debian Linux](https://en.wikipedia.org/wiki/Debian) environment with a basic
Python installation of the same minor version `v3.x` as your local Python
interpreter.

 To make your Apps and Functions useful, you will probably need some third party system packages
or Python libraries. Modal provides a number of options to customize your container images at
different levels of abstraction and granularity, from high-level convenience
methods like `pip_install` through wrappers of core container image build
features like `RUN` and `ENV`. We’ll cover each of these in this guide,
along with tips and tricks for building Images effectively when using each tool.

 Note that Image builders run atop Modal’s [gVisor runtime](/docs/guide/runtime-and-platform#runtime) .



## Add Python packages

 The simplest and most common Image modification is to add a third party
Python package, like [pandas](https://pandas.pydata.org/) .

 You can add Python packages to the environment by passing all the packages you
need to the [Image.uv_pip_install](/docs/sdk/py/latest/Image#uv_pip_install) method,
which installs packages with [uv](https://docs.astral.sh/uv/) :

 ` import modal

datascience_image = (
 modal.Image.debian_slim()
 .uv_pip_install("pandas==2.2.0", "numpy")
)

@app.function(image=datascience_image)
def my_function():
 import pandas as pd
 import numpy as np

 df = pd.DataFrame()
 ... `





 You can include [Python dependency version specifiers](https://peps.python.org/pep-0508/) ,
like `"torch<3"`, in the arguments. But we recommend pinning dependencies
tightly, like `"torch==2.8.0"`, to improve the reproducibility and robustness
of your builds.

 If you run into any issues with [Image.uv_pip_install](/docs/sdk/py/latest/Image#uv_pip_install) , then
you can fallback to [Image.pip_install](/docs/sdk/py/latest/Image#pip_install) which
uses standard [pip](https://pip.pypa.io/en/stable/user_guide/) :

 ` datascience_image = (
 modal.Image.debian_slim(python_version="3.13")
 .pip_install("pandas==2.2.0", "numpy")
) `





 Note that because you can define a different environment for each and every
function if you so choose, you don’t need to worry about virtual
environment management. Containers make for much better separation of concerns!

 If you want to run a specific version of Python remotely rather than just
matching the one you’re running locally, provide the `python_version` as a
string when constructing the base image, like we did above.



## Add local files with `add_local_dir` and `add_local_file`

 Sometimes your containers need a dependency that’s not available on the Internet,
like configuration files or code on your laptop.

 To forward files from your local system use the `image.add_local_dir` and `image.add_local_file` Image methods.

 ` image = modal.Image.debian_slim().add_local_dir("/user/erikbern/.aws", remote_path="/root/.aws") `





 By default, these files are added to your container as it starts up rather than introducing
a new Image layer. This means that the redeployment after making changes is really quick, but
also means you can’t run additional build steps after. You can specify a `copy=True` argument
to the `add_local_` methods to instead force the files to be included in the built Image.



### Add local Python code with `add_local_python_source`

 You can add Python code that’s importable locally to your container
by providing the module name to [Image.add_local_python_source](/docs/sdk/py/latest/Image#add_local_python_source) .

 ` image_with_module = modal.Image.debian_slim().add_local_python_source("local_module")

@app.function(image=image_with_module)
def f():
 import local_module

 local_module.do_stuff() `





 The difference from `add_local_dir` is that `add_local_python_source` takes module names as arguments
instead of a file system path and looks up the local package’s or module’s location via Python’s importing
mechanism. The files are then added to directories that make them importable in containers in the
same way as they are locally.

 This is intended for pure Python auxiliary modules that are part of your project and that your code imports.
Third party packages should be installed via [Image.uv_pip_install](/docs/sdk/py/latest/Image#uv_pip_install) or similar.



### What if I have different Python packages locally and remotely?

 You might want to use packages inside your Modal code that you don’t have on
your local computer. In the example above, we build a container that uses `pandas`. But if we don’t have `pandas` locally, on the computer building the
Modal App, we can’t put `import pandas` at the top of the script, since it would
cause an `ImportError`.

 The easiest solution to this is to put `import pandas` in the function body
instead, as you can see above. This means that `pandas` is only imported when
running inside the remote Modal container, which has `pandas` installed.

 Be careful about what you return from Modal Functions that have different
packages installed than the ones you have locally! Modal Functions return Python
objects, like `pandas.DataFrame`s, and if your local machine doesn’t have `pandas` installed, it won’t be able to handle a `pandas` object (the error
message you see will mention [serialization](https://hazelcast.com/glossary/serialization/) /[deserialization](https://hazelcast.com/glossary/deserialization/) ).

 If you have a lot of Functions and a lot of Python packages, you might want to
keep the imports in the global scope so that every function can use the same
imports. In that case, you can use the [Image.imports](/docs/sdk/py/latest/Image#imports) context manager:

 ` pandas_image = modal.Image.debian_slim().pip_install("pandas", "numpy")

with pandas_image.imports():
 import pandas as pd
 import numpy as np

@app.function(image=pandas_image)
def my_function():
 df = pd.DataFrame()
 ... `





 Because these imports happen before a new container processes its first input,
you can combine this context manager with [Memory Snapshots](/docs/guide/memory-snapshots) to improve [cold start performance](/docs/guide/cold-start#share-initialization-work-across-cold-starts-with-memory-snapshots) for Functions that frequently scale up.



## Install system packages with `.apt_install`

 You can install Linux packages with the [apt package manager](https://www.debian.org/doc/manuals/apt-guide/index.en.html) using [Image.apt_install](/docs/sdk/py/latest/Image#apt_install) :

 ` image = modal.Image.debian_slim().apt_install("git", "curl") `







## Set environment variables with `.env`

 You can change the environment variables that your code sees
(in, e.g., [os.environ](https://docs.python.org/3/library/os.html#os.environ) )
by passing a dictionary to [Image.env](/docs/sdk/py/latest/Image#env) :

 ` image = modal.Image.debian_slim().env({"PORT": "6443"}) `





 Environment variable names and values must be strings.



## Run shell commands with `.run_commands`

 You can supply shell commands that should be executed when building the
Image to [Image.run_commands](/docs/sdk/py/latest/Image#run_commands) :

 ` image_with_repo = (
 modal.Image.debian_slim().apt_install("git").run_commands(
 "git clone https://github.com/modal-labs/gpu-glossary"
 )
) `







## Run a Python function during your build with `.run_function`

 You can run Python code as a build step using the [Image.run_function](/docs/sdk/py/latest/Image#run_function) method.

 For example, you can use this to download model parameters from Hugging Face into
your Image:

 ` import os

def download_models() -> None:
 import diffusers

 model_name = "segmind/small-sd"
 pipe = diffusers.StableDiffusionPipeline.from_pretrained(
 model_name, use_auth_token=os.environ["HF_TOKEN"]
 )

hf_cache = modal.Volume.from_name("hf-cache")

image = (
 modal.Image.debian_slim()
 .pip_install("diffusers[torch]", "transformers", "ftfy", "accelerate")
 .run_function(
 download_models,
 secrets=[modal.Secret.from_name("huggingface-secret")],
 volumes={"/root/.cache/huggingface": hf_cache},
 )
) `





 For details on storing model weights on Modal, see [this guide](/docs/guide/model-weights) .

 Essentially, this is equivalent to running a Modal Function and snapshotting the
resulting filesystem as a new Image. Any kwargs accepted by [@app.function](/docs/sdk/py/latest/App#function) ([Volumes](/docs/guide/volumes) , [Secrets](/docs/guide/secrets) , specifications of
resources like [GPUs](/docs/guide/gpu) ) can be supplied here.

 Whenever you change other features of your Image, like the base Image or the
version of a Python package, the Image will automatically be rebuilt the next
time it is used. This is a bit more complicated when changing the contents of
functions. See the [reference documentation](/docs/sdk/py/latest/Image#run_function) for details.



## Attach GPUs during setup

 If a step in the setup of your Image should be run on an instance with
a GPU (e.g., so that a package can query the GPU to set compilation flags), pass the
desired GPU type when defining that step:

 ` image = (
 modal.Image.debian_slim()
 .pip_install("bitsandbytes", gpu="H100")
) `







## Choose the Image platform

 Modal builds Images for `linux/amd64` platform by default. To build an Image for a
different platform, such as `linux/arm64`, pass a `platform` argument to your Image
constructor. (`debian_slim`, `micromamba`, `from_registry`, `from_dockerfile`, `from_scratch`)

 Modal currently supports:


- `linux/amd64` (default)
- `linux/arm64`

 ` image = modal.Image.debian_slim(platform="linux/arm64").uv_pip_install("numpy") `





 Subsequent build steps, as well as Functions or Sandboxes started with the Image
run on machines which support the given `platform`.



## Use `mamba` instead of `pip` with `micromamba_install`

 `pip` installs Python packages, but some Python workloads require the
coordinated installation of system packages as well. The `mamba` package manager
can install both. Modal provides a pre-built [Micromamba](https://mamba.readthedocs.io/en/latest/user_guide/micromamba.html) base image that makes it easy to work with `micromamba`:

 ` app = modal.App("bayes-pgm")

numpyro_pymc_image = (
 modal.Image.micromamba()
 .micromamba_install("pymc==5.10.4", "numpyro==0.13.2", channels=["conda-forge"])
)

@app.function(image=numpyro_pymc_image)
def sample():
 import pymc as pm
 import numpyro as np

 print(f"Running on PyMC v{pm.__version__} with JAX/numpyro v{np.__version__} backend")
 ... `







## Image caching and rebuilds

 Modal uses the definition of an Image to determine whether it needs to be
rebuilt. If the definition hasn’t changed since the last time you ran or
deployed your App, the previous version will be pulled from the cache.

 Images are cached per layer (i.e., per `Image` method call), and breaking
the cache on a single layer will cause cascading rebuilds for all subsequent
layers. You can shorten iteration cycles by defining frequently-changing
layers last so that the cached version of all other layers can be used.

 In some cases, you may want to force an Image to rebuild, even if the
definition hasn’t changed. You can do this by adding the `force_build=True` argument to any of the Image building methods.

 ` image = (
 modal.Image.debian_slim()
 .apt_install("git")
 .pip_install("slack-sdk", force_build=True)
 .run_commands("echo hi")
) `





 As in other cases where a layer’s definition changes, both the `pip_install` and `run_commands` layers will rebuild, but the `apt_install` will not. Remember to
remove `force_build=True` after you’ve rebuilt the Image, or it will
rebuild every time you run your code.

 Alternatively, you can set the `MODAL_FORCE_BUILD` environment variable (e.g. `MODAL_FORCE_BUILD=1 modal run ...`) to rebuild all images attached to your App.
But note that when you rebuild a base layer, the cache will be invalidated for *all* Images that depend on it, and they will rebuild the next time you run or deploy
any App that uses that base. If you’re debugging an issue with your Image, a better
option might be using `MODAL_IGNORE_CACHE=1`. This will rebuild the Image from the
top without breaking the Image cache or affecting subsequent builds.



## Image builder updates

 Because changes to base images will cause cascading rebuilds, Modal is
conservative about updating the base definitions that we provide. But many
things are baked into these definitions, like the specific versions of the Image
OS, the included Python, and the Modal client dependencies.

 We provide a separate mechanism for keeping base images up-to-date without
causing unpredictable rebuilds: the “Image Builder Version”. The Workspace sets
the default, which you can override in an [Environment’s settings](/settings/workspace-management/environments/all) .
We release a new Image Builder Version every few months but allow you to update
your workspace’s configuration when convenient. After updating, your next
deployment will take longer, because your Images will rebuild. You may also
encounter problems, especially if your Image definition does not pin the version
of the third-party libraries that it installs (as your new Image will get the
latest version of these libraries, which may contain breaking changes).

 You can set the Image Builder Version for your workspace by going to your [workspace settings](/settings/image-builder-version) . This page also documents the
important updates in each version.





 [Images](#images) [What are Images?](#what-are-images) [Add Python packages](#add-python-packages) [Add local files with add_local_dir and add_local_file](#add-local-files-with-add_local_dir-and-add_local_file) [Add local Python code with add_local_python_source](#add-local-python-code-with-add_local_python_source) [What if I have different Python packages locally and remotely?](#what-if-i-have-different-python-packages-locally-and-remotely) [Install system packages with .apt_install](#install-system-packages-with-apt_install) [Set environment variables with .env](#set-environment-variables-with-env) [Run shell commands with .run_commands](#run-shell-commands-with-run_commands) [Run a Python function during your build with .run_function](#run-a-python-function-during-your-build-with-run_function) [Attach GPUs during setup](#attach-gpus-during-setup) [Choose the Image platform](#choose-the-image-platform) [Use mamba instead of pip with micromamba_install](#use-mamba-instead-of-pip-with-micromamba_install) [Image caching and rebuilds](#image-caching-and-rebuilds) [Image builder updates](#image-builder-updates)

 See it in action

 [Define an Image for LLM inference](/docs/examples/llm_inference)
