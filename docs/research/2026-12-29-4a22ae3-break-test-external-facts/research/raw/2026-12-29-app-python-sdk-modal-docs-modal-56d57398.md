---
url: https://modal.com/docs/sdk/py/latest/App
retrieved: 2026-12-29
command: http-keyless scrape https://modal.com/docs/sdk/py/latest/App
statusCode: 200
transport: http-keyless
completeness: full
title: App | Python SDK | Modal Docs
---
[Python SDK Reference](/docs/sdk/py/latest/App) [App](/docs/sdk/py/latest/App)[Client](/docs/sdk/py/latest/Client)[CloudBucketMount](/docs/sdk/py/latest/CloudBucketMount)[Cls](/docs/sdk/py/latest/Cls)[Cluster](/docs/sdk/py/latest/Cluster)[Cron](/docs/sdk/py/latest/Cron)[Dict](/docs/sdk/py/latest/Dict)[Environment](/docs/sdk/py/latest/Environment)[Error](/docs/sdk/py/latest/Error)[FilePatternMatcher](/docs/sdk/py/latest/FilePatternMatcher)[Function](/docs/sdk/py/latest/Function)[FunctionCall](/docs/sdk/py/latest/FunctionCall)[Image](/docs/sdk/py/latest/Image)[OutboundPolicy](/docs/sdk/py/latest/OutboundPolicy)[OutboundRoute](/docs/sdk/py/latest/OutboundRoute)[Period](/docs/sdk/py/latest/Period)[Probe](/docs/sdk/py/latest/Probe)[Proxy](/docs/sdk/py/latest/Proxy)[Queue](/docs/sdk/py/latest/Queue)[Retries](/docs/sdk/py/latest/Retries)[Sandbox](/docs/sdk/py/latest/Sandbox)[SandboxSnapshot](/docs/sdk/py/latest/SandboxSnapshot)[Secret](/docs/sdk/py/latest/Secret)[Server](/docs/sdk/py/latest/Server)[Tunnel](/docs/sdk/py/latest/Tunnel)[Volume](/docs/sdk/py/latest/Volume)[Workspace](/docs/sdk/py/latest/Workspace)[asgi_app](/docs/sdk/py/latest/asgi_app)[batched](/docs/sdk/py/latest/batched)[billing](/docs/sdk/py/latest/billing)[clustered](/docs/sdk/py/latest/clustered)[concurrent](/docs/sdk/py/latest/concurrent)[config](/docs/sdk/py/latest/config)[container_process](/docs/sdk/py/latest/container_process)[current_function_call_id](/docs/sdk/py/latest/current_function_call_id)[current_input_id](/docs/sdk/py/latest/current_input_id)[enable_output](/docs/sdk/py/latest/enable_output)[enter](/docs/sdk/py/latest/enter)[exception](/docs/sdk/py/latest/exception)[exit](/docs/sdk/py/latest/exit)[fastapi_endpoint](/docs/sdk/py/latest/fastapi_endpoint)[forward](/docs/sdk/py/latest/forward)[interact](/docs/sdk/py/latest/interact)[io_streams](/docs/sdk/py/latest/io_streams)[is_local](/docs/sdk/py/latest/is_local)[method](/docs/sdk/py/latest/method)[parameter](/docs/sdk/py/latest/parameter)[sessioned](/docs/sdk/py/latest/sessioned)[types](/docs/sdk/py/latest/types)[web_server](/docs/sdk/py/latest/web_server)[wsgi_app](/docs/sdk/py/latest/wsgi_app)



 Copy page



# App

 ` class App ( object ) `

 A Modal App is a group of functions and classes that are deployed together.

 The app serves at least three purposes:



- A unit of deployment for functions and classes.

- Syncing of identities of (primarily) functions and classes across processes
(your local Python interpreter and every Modal container active in your application).

- Manage log collection for everything that happens inside your code.

 **Registering functions with an app**

 The most common way to explicitly register an Object with an app is through the
`@app.function()` decorator. It both registers the annotated function itself and
other passed objects, like schedules and secrets, with the app:

 ` import modal

 app = modal.App()

 @app.function (
 secrets =[modal.Secret.from_name( "some_secret" )],
 schedule =modal.Period( days = 1 ),
 )
 def foo ():
 pass `

 In this example, the secret and schedule are registered with the app.

 ` __init__ ( self , name = None , *, tags = None , image = None , secrets =[], volumes ={},
 include_source = True ) `

 Construct a new app, optionally with default image, mounts, secrets, or volumes.

 **Parameters**



 name

 str | None




 Optional app name used for registration and lookup.






 tags

 dict[str, str] | None




 Additional metadata to set on the App.






 image

 _Image | None




 Default image for the App (otherwise defaults to `modal.Image.debian_slim()`).






 secrets

 Sequence[_Secret]




 Secrets to add for all Functions in the App. (Default is [] )






 volumes

 dict[str | PurePosixPath, _Volume]




 Volume mounts to use for all Functions. (Default is {} )






 include_source

 bool




 Default for whether Function source files are added to the Modal container (per-function override possible). (Default is True )




 **Usage**

 ` image = modal.Image.debian_slim().pip_install(...)
 secret = modal.Secret.from_name( "my-secret" )
 volume = modal.Volume.from_name( "my-data" )
 app = modal.App( image =image, secrets =[secret], volumes ={ "/mnt/data" : volume}) `

## name

 ` name( self ) `

 The user-provided name of the App.

 **Returns**

 The configured app name, if any.

## app_id

 ` app_id( self ) `

 Return the app_id of a running or stopped app.

 **Returns**

 The app ID when the app has been deployed or run, otherwise None.

## description

 ` description( self ) `

 The App's `name`, if available, or a fallback descriptive identifier.

 **Returns**

 Human-readable description string for the app.

## lookup

 ` lookup(name, *, client = None , environment_name = None , create_if_missing = False ) `

 Look up an App by name or App ID, creating a new App if necessary.

 Note that Apps created through this method will be in a deployed state,
but they will not have any associated Functions or Classes. This method
is mainly useful for creating an App to associate with a Sandbox.

 Passing an App ID (`ap-...`) instead of a name looks up that specific App,
which also works for ephemeral Apps started with `app.run()` and for stopped
Apps. A lookup by ID ignores `environment_name` and cannot be combined with
`create_if_missing`.

 **Parameters**



 name

 str




 App name to resolve or create, or the ID of an existing App.






 client

 _Client | None




 Modal client to use; defaults to `Client.from_env()` when omitted.






 environment_name

 str | None




 Optional environment name; defaults to the configured environment. Ignored when `name` is an App ID.






 create_if_missing

 bool




 If True, create the app when it does not already exist. Not supported when looking up an App by ID. (Default is False )




 **Returns**

 An `App` handle tied to the App record.

 **Usage**

 ` app = modal.App.lookup( "my-app" , create_if_missing = True )
 modal.Sandbox.create( "echo" , "hi" , app =app) `

 Look up an ephemeral App by its ID and read its most recent logs:

 ` app = modal.App.lookup( "ap-Xk7fT2qLm9RzVb4NwYc8Hd" )
 for entry in app.logs.tail( 20 ):
 print (entry.message, end = "" ) `

## get_dashboard_url

 ` get_dashboard_url( self ) `

 Get the dashboard URL for the App.

 **Returns**

 The dashboard URL for the App.

 **Usage**

 ` app = modal.App.lookup( "my-app" )
 print (app.get_dashboard_url()) `

## run

 ` run( self , *, name = None , client = None , detach = False , interactive = False ,
 environment_name = None ) `

 Context manager that runs an ephemeral app on Modal.

 Use this as the main entry point for your Modal application. All calls
to Modal Functions should be made within the scope of this context
manager, and they will correspond to the current App.

 Note that you should not invoke this in global scope of a file where you have
Modal Functions or Classes defined, since that would run the block when the Function
or Cls is imported in your containers as well. If you want to run it as your entrypoint,
consider protecting it with `if __name__ == "__main__"`.

 **Parameters**



 client

 _Client | None




 Modal client to use for the run session.






 detach

 bool




 Whether to detach after starting the app. (Default is False )






 interactive

 bool




 Whether to run in interactive mode. (Default is False )






 environment_name

 str | None




 Optional environment name; defaults to the configured environment.




 **Returns**

 Async context manager yielding this `App` while it is running.

 **Usage**

 ` with app.run():
 some_modal_function.remote() `

 To enable output printing (i.e., to see App logs), use `modal.enable_output()`:

 ` with modal.enable_output():
 with app.run():
 some_modal_function.remote() `

 Note that you should not invoke this in global scope of a file where you have Modal
Functions or Classes defined, since that would run the block when the Function or Cls
is imported in your containers as well. If you want to run it as your entrypoint,
consider protecting it:

 ` if __name__ == "__main__" :
 with app.run():
 some_modal_function.remote() `

 You can then run your script with:

 ` python app_module.py `

## deploy

 ` deploy( self , *, name = None , environment_name = None , tag = "" , client = None ,
 strategy = "rolling" ) `

 Deploy the App so that it is available persistently.

 Deployed Apps will be available for lookup or web-based invocations until they are stopped.
Unlike with `App.run`, this method will return as soon as the deployment completes.

 This method is a programmatic alternative to the `modal deploy` CLI command.

 Unlike with `App.run`, Function logs will not stream back to the local client after the
App is deployed.

 Note that you should not invoke this method in global scope, as that would redeploy
the App every time the file is imported. If you want to write a programmatic deployment
script, protect this call so that it only runs when the file is executed directly.

 **Parameters**



 name

 str | None




 Name for the deployment, overriding any set on the App.






 environment_name

 str | None




 Environment to deploy the App in.






 tag

 str




 Optional metadata that is specific to this deployment. (Default is "" )






 client

 _Client | None




 Alternate client to use for communication with the server.






 strategy

 str




 Deployment strategy. `rolling` (default) shifts traffic gradually to new containers while old ones drain. `recreate` terminates all running containers as part of the deployment before new work starts. (Default is "rolling" )




 **Returns**

 This app instance after deployment completes.

 **Usage**

 ` app = App( "my-app" )
 app.deploy() `

 To enable output printing (i.e., to see build logs), use `modal.enable_output()`:

 ` app = App( "my-app" )
 with modal.enable_output():
 app.deploy() `

 Unlike with `App.run`, Function logs will not stream back to the local client after the App is deployed.

 Note that you should not invoke this method in global scope, as that would redeploy the App every time
the file is imported. If you want to write a programmatic deployment script, protect this call so that it
only runs when the file is executed directly. You can then run your script with:

 ` if __name__ == "__main__" :
 with modal.enable_output():
 app.deploy() `

 Then you can deploy your app with:

 ` python app_module.py `

## local_entrypoint

 ` local_entrypoint( self , *, name = None ) `

 Decorate a function to be used as a CLI entrypoint for a Modal App.

 These functions can be used to define code that runs locally to set up the app,
and act as an entrypoint to start Modal functions from. Note that regular
Modal functions can also be used as CLI entrypoints, but unlike `local_entrypoint`,
those functions are executed remotely directly.

 Note that an explicit [app.run()](https://modal.com/docs/sdk/py/latest/App#run) is not needed, as an
[app](https://modal.com/docs/guide/apps) is automatically created for you.

 **Parameters**



 name

 str | None




 Optional name for the entrypoint; defaults to the function's qualified name.




 **Returns**

 A decorator that registers the wrapped callable as a local CLI entrypoint.

 **Usage**

 ` @app.local_entrypoint ()
 def main ():
 some_modal_function.remote() `

 You can call the function using `modal run` directly from the CLI:

 ` modal run app_module.py `

 Note that an explicit `app.run()` is not needed, as an app is automatically created for you.

 **Multiple entrypoints**

 If you have multiple `local_entrypoint` functions, qualify the name:

 ` modal run app_module.py::app.some_other_function `

 **Parsing arguments**

 If your entrypoint function take arguments with primitive types, `modal run` automatically
parses them as CLI options. For example, the following function can be called with
`modal run app_module.py --foo 1 --bar "hello"`:

 ` @app.local_entrypoint ()
 def main ( foo : int , bar : str ):
 some_modal_function.call(foo, bar) `

 Currently, `str`, `int`, `float`, `bool`, and `datetime.datetime` are supported.
Use `modal run app_module.py --help` for more information on usage.

## function

 ` function( self , *, image = None , schedule = None , env = None , secrets = None , gpu = None ,
 serialized = False , volumes ={}, cpu = None , memory = None , ephemeral_disk = None ,
 min_containers = None , max_containers = None , buffer_containers = None ,
 scaledown_window = None , proxy = None , retries = None , timeout = 300 ,
 startup_timeout = None , name = None , is_generator = None , cloud = None , region = None ,
 routing_region = None , nonpreemptible = False , enable_memory_snapshot = False ,
 block_network = False , restrict_modal_access = False , allow_pickle = True ,
 single_use_containers = False , i6pn = None , include_source = None ,
 experimental_options = None , _experimental_restrict_output = False ,
 max_inputs = None ) `

 Decorator to register a new Modal Function with this App.

 **Parameters**



 image

 _Image | None




 The image to run as the container for the function.






 schedule

 Schedule | None




 An optional Modal Schedule for the function.






 env

 dict[str, str | None] | None




 Environment variables to set in the container.






 secrets

 Collection[_Secret] | None




 Secrets to inject into the container as environment variables.






 gpu

 str | list[str] | None




 GPU request; either a single GPU type or a list of types.






 serialized

 bool




 Whether to send the function over using cloudpickle. (Default is False )






 volumes

 dict[str | PurePosixPath, _Volume | _CloudBucketMount]




 Mount points for Modal Volumes & CloudBucketMounts. (Default is {} )






 cpu

 float | tuple[float, float] | None




 Specify, in fractional CPU cores, how many CPU cores to request. Or, pass (request, limit) to additionally specify a hard limit in fractional CPU cores. CPU throttling will prevent a container from exceeding its specified limit.






 memory

 int | tuple[int, int] | None




 Specify, in MiB, a memory request which is the minimum memory required. Or, pass (request, limit) to additionally specify a hard limit in MiB.






 ephemeral_disk

 int | None




 Specify, in MiB, the ephemeral disk size for the Function.






 min_containers

 int | None




 Minimum number of containers to keep warm, even when Function is idle.






 max_containers

 int | None




 Limit on the number of containers that can be concurrently running.






 buffer_containers

 int | None




 Number of additional idle containers to maintain under active load.






 scaledown_window

 int | None




 Seconds of recent demand considered when deciding whether to scale down containers.






 proxy

 _Proxy | None




 Reference to a Modal Proxy to use in front of this function.






 retries

 int | Retries | None




 Number of times to retry each input in case of failure.






 timeout

 int




 Maximum execution time for inputs and startup time in seconds. (Default is 300 )






 startup_timeout

 int | None




 Maximum startup time in seconds with higher precedence than `timeout`.






 name

 str | None




 Sets the Modal name of the function within the app.






 is_generator

 None | bool




 Set this to True if it's a non-generator function returning a sync or async generator object.






 cloud

 str | None




 Cloud provider to run the function on. Possible values are aws, gcp, oci, auto.






 region

 str | Sequence[str] | None




 Region or regions to run the function on.






 routing_region

 str | None




 Region to route inputs to the function through.






 nonpreemptible

 bool




 Whether to run the function on a nonpreemptible instance. (Default is False )






 enable_memory_snapshot

 bool




 Enable memory checkpointing for faster cold starts. (Default is False )






 block_network

 bool




 Whether to block network access. (Default is False )






 restrict_modal_access

 bool




 Whether to allow this function access to other Modal resources. (Default is False )






 allow_pickle

 bool




 When False, the Function never accepts or returns pickled payloads. Inputs sent as pickle are rejected, return values are never pickled, and exceptions are returned as their string representation and traceback. Arguments and return values must be basic types such as `None`, `bool`, `int`, `float`, `str`, `bytes`, lists and dicts. The Function's containers also turn off the `allow_pickle` setting, so Function calls its code makes don't serialize their inputs with pickle. Not supported for web functions, generators or batched functions. The Function's own code is still pickled when `serialized=True` or when it's defined in a Jupyter notebook. (Default is True )






 single_use_containers

 bool




 When True, containers will shut down after handling a single input. (Default is False )






 i6pn

 bool | None




 Whether to enable IPv6 container networking within the region.






 include_source

 bool | None




 Whether the file or directory containing the Function's source should automatically be included in the container. When unset, falls back to the App-level configuration, or is otherwise True by default.






 experimental_options

 dict[str, Any] | None




 Experimental options for the function.






 _experimental_restrict_output

 bool




 Deprecated; replaced with `allow_pickle=False`. (Default is False )






 max_inputs

 int | None




 Deprecated; replaced with `single_use_containers`.




 **Returns**

 A decorator that registers the wrapped callable or partial as a Modal `Function`.

## cls

 ` cls ( self , *, image = None , env = None , secrets = None , gpu = None , serialized = False ,
 volumes ={}, cpu = None , memory = None , ephemeral_disk = None , min_containers = None ,
 max_containers = None , buffer_containers = None , scaledown_window = None ,
 proxy = None , retries = None , timeout = 300 , startup_timeout = None , cloud = None ,
 region = None , routing_region = None , nonpreemptible = False ,
 enable_memory_snapshot = False , block_network = False ,
 restrict_modal_access = False , single_use_containers = False , i6pn = None ,
 include_source = None , experimental_options = None ,
 _experimental_restrict_output = False , allow_pickle = True , max_inputs = None ) `

 Decorator to register a new Modal [Cls](https://modal.com/docs/sdk/py/latest/Cls) with this App.

 **Parameters**



 image

 _Image | None




 The image to run as the container for the class service.






 env

 dict[str, str | None] | None




 Environment variables to set in the container.






 secrets

 Collection[_Secret] | None




 Secrets to inject into the container as environment variables.






 gpu

 str | list[str] | None




 GPU request; either a single GPU type or a list of types.






 serialized

 bool




 Whether to send the class over using cloudpickle. (Default is False )






 volumes

 dict[str | PurePosixPath, _Volume | _CloudBucketMount]




 Mount points for Modal Volumes & CloudBucketMounts. (Default is {} )






 cpu

 float | tuple[float, float] | None




 Specify, in fractional CPU cores, how many CPU cores to request. Or, pass (request, limit) to additionally specify a hard limit in fractional CPU cores. CPU throttling will prevent a container from exceeding its specified limit.






 memory

 int | tuple[int, int] | None




 Specify, in MiB, a memory request which is the minimum memory required. Or, pass (request, limit) to additionally specify a hard limit in MiB.






 ephemeral_disk

 int | None




 Specify, in MiB, the ephemeral disk size for the Function.






 min_containers

 int | None




 Minimum number of containers to keep warm, even when Function is idle.






 max_containers

 int | None




 Limit on the number of containers that can be concurrently running.






 buffer_containers

 int | None




 Number of additional idle containers to maintain under active load.






 scaledown_window

 int | None




 Seconds of recent demand considered when deciding whether to scale down containers.






 proxy

 _Proxy | None




 Reference to a Modal Proxy to use in front of this function.






 retries

 int | Retries | None




 Number of times to retry each input in case of failure.






 timeout

 int




 Maximum execution time for inputs and startup time in seconds. (Default is 300 )






 startup_timeout

 int | None




 Maximum startup time in seconds with higher precedence than `timeout`.






 cloud

 str | None




 Cloud provider to run the function on. Possible values are aws, gcp, oci, auto.






 region

 str | Sequence[str] | None




 Region or regions to run the function on.






 routing_region

 str | None




 Region to route inputs to the function through.






 nonpreemptible

 bool




 Whether to run the function on a non-preemptible instance. (Default is False )






 enable_memory_snapshot

 bool




 Enable memory checkpointing for faster cold starts. (Default is False )






 block_network

 bool




 Whether to block network access. (Default is False )






 restrict_modal_access

 bool




 Whether to allow this class access to other Modal resources. (Default is False )






 single_use_containers

 bool




 When True, containers will shut down after handling a single input. (Default is False )






 i6pn

 bool | None




 Whether to enable IPv6 container networking within the region.






 include_source

 bool | None




 When `False`, don't automatically add the App source to the container.






 experimental_options

 dict[str, Any] | None




 Experimental options for the class service.






 _experimental_restrict_output

 bool




 Deprecated; replaced with `allow_pickle=False`. (Default is False )






 allow_pickle

 bool




 When False, no method accepts or returns pickled payloads, and constructor parameters are never pickled. Inputs sent as pickle are rejected, return values are never pickled, and exceptions are returned as their string representation and traceback. Arguments and return values must be basic types such as `None`, `bool`, `int`, `float`, `str`, `bytes`, lists and dicts. The class's containers also turn off the `allow_pickle` setting, so Function calls its code makes don't serialize their inputs with pickle. Not supported for classes with web, generator or batched methods. The class's own code is still pickled when `serialized=True` or when it's defined in a Jupyter notebook. (Default is True )






 max_inputs

 int | None




 Deprecated; replaced with `single_use_containers`.




 **Returns**

 A decorator that registers the wrapped class or partial as a Modal `Cls`.

## server

 ` server( self , *, image = None , env = None , secrets = None , gpu = None , serialized = False ,
 volumes ={}, cpu = None , memory = None , ephemeral_disk = None ,
 target_concurrency = None , max_concurrency = None , min_containers = None ,
 max_containers = None , buffer_containers = None , scaleup_window = None ,
 scaledown_window = None , startup_timeout = 30 , name = None , port = 8000 ,
 unauthenticated = False , h2_enabled = False , exit_grace_period = 0 ,
 routing_region = "us-east" , compute_region = None , cloud = None ,
 nonpreemptible = False , proxy = None , i6pn = None , enable_memory_snapshot = False ,
 include_source = None , restrict_modal_access = False , experimental_options = None ) `

 Decorator to register a new Modal Server with this App.

 Servers run HTTP servers that are started in a `@modal.enter()` method.
Unlike `@app.cls()`, servers only expose HTTP endpoints and do not
support `.remote()` method calls.

 See the [guide](https://modal.com/docs/guide/servers) for more information.

 **Parameters**



 image

 _Image | None




 The image to run as the container for the server.






 env

 dict[str, str | None] | None




 Environment variables to set in the container.






 secrets

 Collection[_Secret] | None




 Secrets to inject into the container as environment variables.






 gpu

 str | list[str] | None




 GPU request; either a single GPU type or a list of types.






 serialized

 bool




 Whether to send the server class over using cloudpickle. (Default is False )






 volumes

 dict[
 str | PurePosixPath, _Volume | _CloudBucketMount
 ]




 Mount points for Modal Volumes & CloudBucketMounts. (Default is {} )






 cpu

 float | tuple[float, float] | None




 Specify, in fractional CPU cores, how many CPU cores to request. Or, pass (request, limit) to additionally specify a hard limit in fractional CPU cores. CPU throttling will prevent a container from exceeding its specified limit.






 memory

 int | tuple[int, int] | None




 Specify, in MiB, a memory request which is the minimum memory required. Or, pass (request, limit) to additionally specify a hard limit in MiB.






 ephemeral_disk

 int | None




 Specify, in MiB, the ephemeral disk size for the server.






 target_concurrency

 float | None




 Target number of concurrent requests per container; 0 disables autoscaling. May be fractional, e.g. 1.5 to target three concurrent requests per two containers.






 max_concurrency

 int | None




 Maximum number of concurrent requests per container. Requests above this limit receive a 429 response. If set to 0 or unset, request concurrency is unlimited.






 min_containers

 int | None




 Minimum number of containers to keep running regardless of demand.






 max_containers

 int | None




 Limit on the number of containers that can be concurrently running.






 buffer_containers

 int | None




 Extra containers to scale up beyond current demand.






 scaleup_window

 int | None




 Seconds of sustained demand required before scaling up new containers.






 scaledown_window

 int | None




 Seconds of recent demand considered when deciding whether to scale down containers.






 startup_timeout

 int




 Maximum container startup time in seconds. (Default is 30 )






 name

 str | None




 Sets the Modal name of the function within the app, defaults to class name.






 port

 int




 Port the HTTP server listens on. (Default is 8000 )






 unauthenticated

 bool




 Whether the endpoint requires proxy authentication; required by default. (Default is False )






 h2_enabled

 bool




 Enable HTTP/2. (Default is False )






 exit_grace_period

 int




 Grace period for in-flight requests on shutdown. (Default is 0 )






 routing_region

 str




 Region to route Server requests through. (Default is "us-east" )






 compute_region

 str | Sequence[str] | None




 Region(s) where containers can be scheduled.






 cloud

 str | None




 Cloud provider (aws, gcp, oci, auto).






 nonpreemptible

 bool




 Whether to use non-preemptible instances. (Default is False )






 proxy

 _Proxy | None




 Modal Proxy to use in front of this server.






 i6pn

 bool | None




 Enable IPv6 container networking.






 enable_memory_snapshot

 bool




 Enable memory checkpointing. (Default is False )






 include_source

 bool | None




 Whether to add source to container.






 restrict_modal_access

 bool




 Whether to deny this server's containers access to other Modal resources, such as Functions, Queues and Dicts. (Default is False )






 experimental_options

 dict[str, Any] | None




 Experimental options.




 **Usage**

 ` @app.server ( port = 8000 , routing_region = "us-east" )
 class MyServer :
 @modal.enter ()
 def start ( self ):
 self .proc = subprocess.Popen([ "python3" , "-m" , "http.server" , "8000" ])

 @modal.exit ()
 def stop ( self ):
 self .proc.terminate() `

## include

 ` include( self , /, other_app, inherit_tags = True ) `

 Include another App's objects in this one.

 Useful for splitting up Modal Apps across different self-contained files.

 When `inherit_tags=True` any tags set on the other App will be inherited by this App
(with this App's tags taking precedence in the case of conflicts).

 **Parameters**



 other_app

 "_App"




 App whose registered functions and classes are merged into this app.






 inherit_tags

 bool




 If True, merge tags from `other_app` into this app (this app wins on conflicts). (Default is True )




 **Returns**

 This app instance for chaining.

 **Usage**

 ` app_a = modal.App( "a" )
 @app_a.function ()
 def foo ():
 ...

 app_b = modal.App( "b" )
 @app_b.function ()
 def bar ():
 ...

 app_a.include(app_b)

 @app_a.local_entrypoint ()
 def main ():
 # use function declared on the included app
 bar.remote() `

## set_tags

 ` set_tags( self , tags, *, client = None ) `

 Attach key-value metadata to the App.

 Tag metadata can be used to add organization-specific context to the App and can be
included in billing reports and other informational APIs. Tags can also be set in
the App constructor.

 Any tags set on the App before calling this method will be removed if they are not
included in the argument (i.e., this method does not have `.update()` semantics).

 **Parameters**



 tags

 Mapping[str, str]




 Complete tag set to store on the app (replaces previous tags).






 client

 _Client | None




 Modal client to use for the RPC.




## get_tags

 ` get_tags( self , *, client = None ) `

 Get the tags that are currently attached to the App.

 **Parameters**



 client

 _Client | None




 Modal client to use for the RPC.




 **Returns**

 Tags as a map from key to value.

## stop

 ` stop( self , *, client = None ) `

 Stop the App.

 Stopping an App terminates all of its running containers and sandboxes and prevents
new inputs from being processed.

 **Examples:**

 ` app = modal.App.lookup( "my-app" )
 app.stop() `

 **Parameters**



 client

 _Client | None




 Modal client to use for the RPC.




## logs

 ` logs: AppLogsManager `

 Access logs for an `App`.

 Use [fetch()](#logsfetch)
to read logs from a UTC time range, [tail()](#logstail)
to read the most recent logs, and [stream()](#logsstream)
to follow new logs as they arrive.

 **See Also**



- [modal app logs](https://modal.com/docs/cli/latest/app#modal-app-logs):
 CLI access to logs for an App.

### logs.fetch

 ` fetch( self , *, since, until = None , source = None , search_text = "" ) `

 Fetch App logs corresponding to the date range and filters.

 **Parameters**



 since

 datetime




 Start date to fetch logs from. Must be in UTC or timezone-naive, which is interpreted as local time.






 until

 datetime | None




 Defaults to current date if None. Must be in UTC or timezone-naive, which is interpreted as local time.






 source

 LogSource | None




 Filter by source: 'stdout', 'stderr', or 'system'.






 search_text

 str




 Filter by search text. (Default is "" )




 **Yields**

 `LogEntry` objects in chronological order.

 **Usage**

 ` app = modal.App.lookup( "my-app" )

 for entry in app.logs.fetch(
 since =datetime.now() - timedelta( hours = 4 ),
 source = "stdout" ,
 ):
 print (entry.message, end = "" ) `

### logs.tail

 ` tail( self , entries = 100 , *, source = None ) `

 Fetch the most recent App logs.

 **Parameters**



 entries

 int




 The number of log entries to return. (Default is 100 )






 source

 LogSource | None




 Filter by source: 'stdout', 'stderr', or 'system'.




 **Yields**

 `LogEntry` objects in chronological order.

 **Usage**

 ` app = modal.App.lookup( "my-app" )

 for entry in app.logs.tail( 20 ):
 print (entry.message, end = "" ) `

### logs.stream

 ` stream( self , timeout = None ) `

 Stream new App logs until the timeout is reached.

 **Parameters**



 timeout

 float | None




 Number of seconds to wait between log entries before terminating the stream. By default, this will block until it is interrupted.




 **Yields**

 `LogEntry` objects as they arrive.

 **Usage**

 ` app = modal.App.lookup( "my-app" )

 for entry in app.logs.stream( timeout = 60 ):
 print (entry.message, end = "" ) `

## sandboxes

 ` sandboxes: AppSandboxesManager `

 Namespace for the Sandboxes belonging to this App.

### sandboxes.stats

 ` stats( self , *, since, until = None , group_by_tags = None , tags = None ) `

 Return statistics for this App's Sandboxes over a time range, optionally grouped by tag values.

 The maximum time range is 7 days.

 **Parameters**



 since

 datetime




 The beginning of the time range, inclusive, on a UTC hour boundary. Values without a timezone are interpreted as local time.






 until

 datetime | None




 The end of the time range, exclusive, on a UTC hour boundary. If omitted, this defaults to the current time. Values without a timezone are interpreted as local time.






 group_by_tags

 Sequence[str] | None




 Tag names to group by. Sandboxes with the same values for these names form one group; a name not present on a Sandbox counts as `None`. If omitted, all matching Sandboxes are returned as a single group.






 tags

 dict[str, str] | None




 Only include Sandboxes that have at least these tags.




 **Yields**

 `SandboxGroupStats` objects, one per combination of tag values, with the following fields:



- `tags`: the value of each name in `group_by_tags` for the group's Sandboxes, `None` where not present.

- `cost`: total cost in USD as a `decimal.Decimal`, the sum of `cost_by_resource`.

- `cost_by_resource`: cost in USD as `decimal.Decimal`s, by billed resource: `CPU`, `Memory`, and GPU
types such as `H100`. The resource names are subject to change as Modal's billing model evolves.

 **Raises**



- `InvalidError`: If the time range is invalid or there are more than 10,000 groups.

 **Usage**

 ` app = modal.App.lookup( "my-app" )
 since = datetime.now(timezone.utc).replace( minute = 0 , second = 0 , microsecond = 0 ) - timedelta( days = 1 )
 for group in app.sandboxes.stats( since =since, group_by_tags =[ "team" ]):
 print (group.tags, group.cost, group.cost_by_resource) `

## stats

 ` stats( self , *, since = None , until = None ) `

 Return aggregate Function, Server, and Sandbox statistics for this App.

 The default window is the most recent hour. Windows can span at most seven days,
with a start in the past 30 days.

 App stats show total call counts, request counts, and the count of active and errored containers in
the time window. The count of sandboxes that finished in the interval as well as the count
that were still running as of the end of the window is also returned.

 The available stats and their definitions are subject to change and are provided
on a best-effort basis. They may be delayed or incomplete.

 **Parameters**



 since

 datetime | None




 The beginning of the time range, inclusive. If omitted, this defaults to an hour before `until`. Values without a timezone are interpeted as local time.






 until

 datetime | None




 The end of the time range, exclusive. If omitted, this defaults to current time. Values without a timezone are interpeted as local time.




 **Usage**

 ` stats = modal.App.lookup( "my-app" ).stats()
 print (stats.functions.total.calls.failed)
 print (stats.functions[ "embed" ].counts.containers.errors) `

## info

 ` info( self , refresh = False ) `

 Return information for a modal `App`.

 The information returned includes the App's ID, member functions and servers,
as well as basic lifecycle information, e.g. who created the app and when.

 **Parameters**



 refresh

 bool




 Whether to fetch the latest info. By default, false, so the info corresponds the App state at the time of the previous lookup. (Default is False )




 **Returns**

 `AppInfo` object.

 **See Also**



- [AppInfo](https://modal.com/docs/sdk/py/latest/types#appinfo)





 [App](#app) [name](#name) [app_id](#app_id) [description](#description) [lookup](#lookup) [get_dashboard_url](#get_dashboard_url) [run](#run) [deploy](#deploy) [local_entrypoint](#local_entrypoint) [function](#function) [cls](#cls) [server](#server) [include](#include) [set_tags](#set_tags) [get_tags](#get_tags) [stop](#stop) [logs](#logs) [fetch](#logsfetch) [tail](#logstail) [stream](#logsstream) [sandboxes](#sandboxes) [stats](#sandboxesstats) [stats](#stats) [info](#info)
