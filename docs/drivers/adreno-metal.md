# AdrenoMetal

Native split DS prototype: runtime patch 0095 negotiates versioned private query/begin functions with Turnip. `m2v-ds-native=1` or sibling flag `NativeAdrenoMetal.ds-native=1` selects independent optimal D32/S8 2D single-sample equal-size views. Source identities stay fixed; both images enter barriers, submission manifests and retirement. Clear/GMEM paths use their real planes, depth retains LRZ/UBWC. Unsupported pairs retain the compatibility path. The opt-in Genshin probe reports exact-plane/color mismatches and actual private begin calls; hardware qualification is pending.

Private single-sample D32/S8 render targets can choose shared D32S8 storage at first paired use. Logical metadata stays separate; aspect views, later passes and blits use the same image. Placements are immutable after first GPU use or descriptor export. Pipeline variants cover single-aspect passes. Runtime patch 0094 and the shared-storage regression compare exact pixels with ordinary combined rendering: both direct paths record zero compatibility copies. `m2v-ds-shared=0` or sibling marker `NativeAdrenoMetal.ds-shared-disabled` restores independent placement.

Runtime patch 0093 provides native depth/stencil feedback for comparison with `m2v-ds-feedback=1`; shadows remain the default. It covers image usage, static/dynamic pipeline flags, both attachment layouts and full render-boundary ordering. The alternating Linux ICD regression compares complete color hashes and copy traffic for depth and unsigned stencil reads. Uke GMEM behavior and frame-time qualification are pending.

Separate depth/stencil copies honor per-aspect Load/Store actions and rounded regions. Adjacent passes with the same owned pair in one command buffer retain packed contents. Other encoders, events, changed attachments and commit materialize writes; imported and alias-capable storage uses immediate writeback. Source ownership survives early frontend release. Process-start controls `NATIVE_METAL_DS_PRUNE=0` and `NATIVE_METAL_DS_CONTINUE=0` restore the reference paths; the C ABI exposes copy-command, payload-byte and reuse counts.

Depth/stencil reads within a render pass use per-draw GPU shadows, refreshed after barriers, with one copy region per aspect. Unity's explicit ShaderRead | RenderTarget allocation for compressed assets keeps its Metal metadata while allocating the native sampling image; an actual render pass using that compressed image is refused.

Separate Depth32Float and Stencil8 attachments use a per-queue packed D32S8 image with GPU plane copies before and after the pass. Pipeline formats and attachment sampling are normalized; Load/Clear/Store and pixels outside the rounded render band are preserved. Single-sample, non-layered passes without resolves are supported. Unknown usage on compressed textures enables sampling and format views, without requesting attachment writes.

Releasing an enqueued, uncommitted frontend command buffer removes its runtime FIFO reservation before dropping the handle. Committed work retains its queue order and callbacks. The queue regression covers 128 reservation/release cycles and an already-committed follower behind a discarded head; the Uke Genshin candidate awaits hardware qualification.

iPadOS NV12/P010 imports use a weak cache in application clients and BackBoard. Import ownership retains the IOSurface mapping; only in-flight compositing or YCbCr conversion marks it in use. Cached textures therefore allow completed frames to return to their pool. Conversion callbacks retain the source through GPU completion and balance use counts on every failure path. The original surface-import C ABI remains available alongside the callback-aware entry point.

The Linux regression executes the actual frontend import/cache-hit function against cached NV12/P010 surfaces. The Rust source-use tests cover 10,000 reuse cycles, overlapping completion, caller release and failure before submission. Uke hardware playback qualification is pending for this revision.

Uke accepts older metallib layouts with no extended-header tag list. Section offsets bound an existing header, and metadata and bitcode hash validation remain enabled. Consumer patches are replayed in a source checkout keyed by the translator pin and patch content; unrelated experimental checkouts remain separate.

The temporary Phigros font sampler, atlas snapshots and diagnostic logs have been removed after device acceptance. Offline regressions retain coverage for the command-buffer lock and glyph-upload blit fixes; the recorded device evidence remains archived.

Both buffer-to-texture and texture-to-buffer blit overloads with `options:MTLBlitOptionNone` now use the existing validated copy path. Unity uses the options selector for dynamic glyph atlas updates; leaving that selector unimplemented retained its initialized atlas bytes. Nonzero aspect/layout options use the runtime's validated options API. Linux recording peers check the actual overloads, and the Metal suite tests an offset, row-padded A8 subregion round trip.

Command-buffer callbacks and counted IOSurface retirement use separate private mutexes instead of the public Objective-C object monitor. Applications may hold the command buffer monitor while waiting for completion. Scheduled and completed handlers run outside the private mutex, and scheduling state is atomic. The Linux monitor reproducers execute the actual scheduling and retirement methods, including empty/shared surface lists and repeated cleanup; the Metal host scheduling suite covers successful and refused commands under a caller-held monitor.

The bridge builds against the metal2vulkan `87a869f7` development commit and the project build tree recorded in `scripts/data/gpu-metal-vulkan-inputs.json`. Metal memoryless attachments use private backing with attachment-only access. The upstream runtime reports gaps for tile dispatch and combined YCbCr and XR10 IOSurface textures. Individual IOSurface planes with supported formats use the runtime's buffer-backed textures.

Turnip vertex binding checks command-substream allocation before writing packets. Allocation failures invalidate recording with the original error. `scripts/check-turnip-vertex-allocation.py` exercises the actual function with failing and successful allocation peers. Reused builds must have the selected source directory in Meson's source identity.

With `diag=1`, recovery diagnostics match the runtime's public `Degradation::DeviceRecovered.code()`, including the `metal2vulkan-degrade-` prefix. Recovered-object refusals also preserve the first loss's source location. Recovery and resource lifetime are unchanged.
::: warning LLM-Docs progress and PR requirement
Before modifying `AdrenoMetal` or submitting a GPU pull request, check [UniXNU/LLM-Docs](https://github.com/UniXNU/LLM-Docs) for current progress, boot arguments, known limits, and previous findings. Any GPU pull request must update `UniXNU/LLM-Docs` and cross-link both pull requests per [CONTRIBUTING.md](https://github.com/UniXNU/LLM-Docs/blob/main/CONTRIBUTING.md).
:::

AdrenoMetal publishes a Metal device through `MTLAddDevice`. It translates AIR through metal2vulkan, compiles SPIR-V with Turnip, and submits work to [Adreno740](/drivers/adreno740). Firmware, power votes and display integration come from the board.

## Development runtime integration

AdrenoMetal builds against the `UniXNU/metal2vulkan` fork (`development` branch).
Its source revision and file checksums are pinned in
`scripts/data/gpu-metal-vulkan-inputs.json`. The UniXNU runtime and translator
changes use the pinned fork plus the ordered runtime patches recorded by `scripts/build-adreno-metal-bridge.py`. Uke also retains patches 0087–0094 for pipeline publication, argument layout and optional metallib headers.

```sh
python3 scripts/check-metal2vulkan-pin.py --latest
python3 scripts/build-adreno-metal-bridge.py --target macos27 --check-only
```

The target check type-checks arm64e without linking a plugin or assembling an
image.

Memoryless textures use pooled private storage. Two-plane YCbCr IOSurfaces
convert via compute with seed-tracked refreshes. Read-only no-copy host-memory
buffer imports and zero-copy in-place linear textures (with
`VK_EXT_attachment_feedback_loop_layout`) are supported, and cubic samplers fall
back to linear filtering. Tile pipelines, extended-range conversions and kernels
requiring the external stage helper remain unintegrated and report errors.
Runtime v2 exposes no resource overlap query, so the frontend retains its
conservative dependency wait.

The native display driver presents completed images. Runtime initialization
uses the explicit nonpresenting instance contract, which omits surface and
swapchain requirements and retains all rendering and memory checks. DEBUG
device-open failures include the full runtime reason in stderr and `timing.log`.

## Rendering and interfaces

| Area | Behavior |
| --- | --- |
| MSAA policy | All clients use one sample for textures, pipelines and render passes by default. Resolve targets receive the rendered output; load and store-and-resolve preserve the source. `NATIVE_METAL_SINGLE_SAMPLE=0` preserves a process's requested sample counts; `1` forces single-sample rendering. |
| Indirect resources | Single and batch `useResource` and `useHeap` declarations retain their owners through GPU completion. Compute and render barriers use the runtime hazard tracking. |
| Native display | IOSurface writes publish scheduling after the final driver submission, so the display fence snapshot includes the current frame without waiting for GPU completion. |
| Heap resources | Buffer and texture `makeAliasable` release their heap ranges. |
| Texture layout | The frontend retains `allowGPUOptimizedContents` metadata. Runtime v2 does not expose a separate layout-policy option. |
| Texture channels | Texture descriptors and views preserve all four swizzles, including explicit zero and one. |
| Copies and raster state | Blits cover the requested mip and slice ranges. Viewport and scissor setters forward every entry, up to 16. |
| Compressed input | A zero-length no-copy compressed texture infers its DroidVM layout size and retains the owner's deallocator through use. |
| Source compilation | `mathMode` selects safe, relaxed or fast arithmetic. `mathFloatingPointFunctions` independently selects fast or precise FP32 functions. Older option objects use `fastMathEnabled`. |
| Functions | Function constant dictionaries expose names, indices and types. Function and compute-pipeline completion selectors report results. `specializedName` is the exported name; source lookup retains the original definition. |
| Constant tables | Dynamically indexed constant tables larger than 4 KiB use shared constant storage. Constant pointer casts and GEP expressions retain their offsets. |
| Memory accounting | Device allocation totals include pooled, dedicated and imported backing. Texture sizes come from their backing allocation. The recommended working set is RAM / 4, capped at 2 GiB. |
| Queue capacity | `newCommandQueueWithMaxCommandBufferCount:` uses the runtime's outstanding-buffer limit. Uncommitted destruction releases a slot; completion releases it after handlers return. |

A render pass that fails encoding returns an encoder and reports a command-buffer error. This supports callers that cache encoder methods.

Uniform shader arrays span the aligned device uniform range limit. This covers the residual offset of a binding within a shared descriptor range. The compiler cache identity includes the array layout semantics.


Small buffers share 64 KiB blocks with 256-byte placement alignment. Placement
leases live until the runtime releases every GPU reference. The runtime expires
idle allocations after 250 ms and retains at most one 16 MiB reserve per memory
class. Imported writable memory keeps a stable Darwin VM alias until Vulkan
releases the import. Reusing the caller's address does not replace the live
import's pages.

## Native half arithmetic

On A740, half FMA uses float32 multiply-add followed by conversion to half, with a one-half-ULP bound for normal half operands and results. Half division scales both operands by the same power of two to keep the native divisor in `[2^-14, 2^14]`: large divisors use `2^-2`, small divisors use `2^10`. Normal operands and results follow Vulkan's 2.5-half-ULP bound; the device's float controls determine denormal behavior.

Other eligible half operations use `RelaxedPrecision` with `HalfChainPolicy::AtExits`. The source-derived arithmetic inventory records each operation's `PrecisionNote`; the runtime policy log records the selected device capabilities.

Run the source audit against the selected core and translator checkouts:

```sh
python3 drivers/AdrenoMetal/tools/audit-runtime-fast-paths.py \
  --core /path/to/UniXNU --translator /path/to/metal2vulkan \
  --mesa-source /path/to/mesa --output build/runtime-fast-paths.json
```

The report lists policy defaults, Turnip options and each arithmetic gate's availability in the selected revision. `--runtime-policy` attaches a captured device profile and runtime verdicts.

## Cache and priority

Clients with the same UID use `Library/Caches/org.unixnu.metal` under their account home when writable. Sandbox restrictions select a private cache. `NATIVE_METAL_SHARED_CACHE_DIR` selects another shared root; an empty value disables sharing. The cache covers Apple frontend output, runtime artifacts and Turnip IR3. Concurrent pack imports use distinct temporary files. Pipeline journals are per process.

Submission placement follows the rewritten runtime's device checks. The old
`metal-flow` mode selection and v1 `FL` counters are unavailable.

Turnip chooses tile memory or system memory for each render pass, and concurrent binning is on. `tu-debug=<flags>` sets `TU_DEBUG` for every Metal process: `gmem` renders every pass in tile memory and `nocb` turns concurrent binning off. `tum=a` alternates between Turnip's choice and tile memory every eight seconds for measurement.

Logical Metal queues share one Vulkan queue and kernel queue per process. The frontend forwards the most urgent **current** request among live queues. Lowering or destroying a queue removes its boost. Getters report each queue's own request; setters report backend acceptance. The kernel chooses foreground or background priority from the task's GPU role. Priority policy does not use process names.

## Shader priming and diagnostics

Source and packaging: [AdrenoMetal](https://github.com/UniXNU/AdrenoMetal/pull/38), [UniXNU](https://github.com/UniXNU/UniXNU/pull/271), [sheng](https://github.com/UniXNU/UniXNU-sheng/pull/107).

On macOS, open **Shader Cache** and click **Start** to compile the system inventory. The window shows library progress, compiled functions, failures and missing inputs. **Stop** finishes the current compilation before stopping. Starting again keeps successful checkpoints and retries failed entries. Administrator authorization gives the worker access to the shared system cache. Closing the window keeps the requested task running.

The macOS addon installs `/Applications/Shader Cache.app` and a login agent that registers it with LaunchServices in each Aqua session. Registration does not start shader compilation. Build it with the macOS plugin:

```sh
python3 scripts/build-adreno-metal-plugin.py --target macos27 --no-replay
```

The runtime build inventories `.metallib` files from OS, SystemOS and App. The worker uses reflected constants and vertex inputs for default compute pipelines and BGRA8/RGBA16Float render variants. Apple GPU machine-code archives are counted separately. A library enters `prime-done` after all selected variants compile. Missing inputs and refused variants produce an incomplete result.

The worker stores status in `shader-cache.plist`, its active-task lock in `shader-cache.lock`, and checkpoints beside `prime.log` under `/private/var/tmp/NativeAdrenoMetal.cache`. Checkpoints retain the translator and Turnip identity. All Metal clients read the shared cache through `/Library/GPUBundles/NativeAdrenoMetal.cache`.

Read status or summarize a captured cache:

```sh
'/Applications/Shader Cache.app/Contents/MacOS/ShaderCache' --status
python3 scripts/analyze-metal-prime.py CAPTURED_CACHE_DIRECTORY
```

On iPadOS, the render server compiles the inventory while idle and reports progress through `PR`, `PRb` and `PRc`.

With `diag=1`, `MEM2` records live memory gauges and `RT2` records submissions,
copies, pipeline creation, cache activity, allocations and first-use waits. The
old runtime-v1 statistics queries report an unavailable schema. The bounded bridge
ring records commit and completion events; it does not provide Vulkan submission
timestamps. Detailed sampling stays off in release configurations.

With `diag=1` or `gpu-trace=1`, the system cache also holds bounded `timing.log` (512 KiB) and `runtime-policy.log` (64 KiB). The timing log contains per-encoder timings and command buffers taking at least 8 ms. The policy log records the actual device policy, float controls and runtime path checks. Both files are included in sheng's diagnostic export.

Imported surfaces and padded textures take the runtime's in-place route after its device check accepts the layout and usage. The runtime selects submission grouping and queue sharing from the device's supported capabilities and its submission checks. Idle resource cleanup waits for the next expiration deadline.

## Performance acceptance

Use a fixed scene, display mode, battery range and temperature range. Record the source revisions and window state with the capture. The performance target has these checks:

| Area | Target |
| --- | --- |
| Shader coverage | This boot's whole-system pass reports complete, with every eligible library finished and no failed or missing entry. The warmed scene adds no compilation misses. |
| Fast paths | Every policy field has a recorded device-capability decision. Supported native approximate operations retain their required precision semantics. |
| Frame cadence | During continuous animation, the 99th-percentile display interval fits one scan period, allowing timestamp resolution. At 120 Hz the period is 8.333 ms. |
| Scheduling | GPU-ready work has at most 0.25 ms of avoidable scheduling delay at the 99th percentile. Every larger interval has a trace identifying its dependency or bottleneck. |
| Hardware throughput | Isolated arithmetic and bandwidth probes reach at least 95 percent of the same device's calibrated native throughput with matching formats, precision, clocks and temperature. |
| Correctness | The scene completes with matching output, no GPU faults or recovery, and no client crashes. |

Compare CPU and GPU durations within their own clock domains. Calibrate timestamps before combining them. Retain the capture for each unmet target and use it to select the next change.

## Build and checks

From the resolved iOS 27 target tree:

```sh
python3 scripts/build-turnip-darwin.py --target ios27
python3 scripts/build-adreno-metal-plugin.py --target ios27
python3 scripts/check-native-metal-frontend-host.py
```

`NMB_PREBUILT_BRIDGE` selects a bridge archive metadata file. The builder checks its target, translator tree, component, wrapper, fixtures, manifest and archive digest against the selected sources before reuse. Source builds retain a two-hour Cargo budget. `python3 scripts/package-metal-bridge.py OUTPUT.tar.zst --target macos27` packages the current archive, its identity and tracked component sources for CI reuse.

The normal build uses the pinned `UniXNU/metal2vulkan` fork and recorded Turnip patches, and enables Mesa's disk shader cache. The host check programs exercise rendered pixels, resolves, resource aliasing, swizzles, copies, callbacks, queue limits and priority aggregation. End-to-end macOS 27.3 rendering, zero-copy host-import linear textures and fault-free SMMU/GPU execution have been validated on `sheng`.

See the [GPU adaptation procedure](/porting/gpu) for staging and board inputs.

Frame diagnostics retain allocation, command, completion and GPU/display timing. Pixel capture is disabled. See [GPU frame diagnostics](/porting/gpu-diagnostics).

With `gpu-trace=1`, kernel event 65 identifies the Metal device and command queue used by `iconservicesagent`. Up to eight `metal-work` records report completion status, draw count and dispatch count for command buffers with GPU work.

`wallpaper-freeze=1` isolates wallpaper rendering. A Poster renderer retains its first successfully drawn and stored IOSurface output of at least two million pixels, then parks later command buffers before runtime submission. Parked buffers remain committed and unscheduled; their owners and queue leases stay retained. Previously submitted work completes normally. PosterBoard, backboardd and other clients continue submitting. The mode defaults to off.

Detailed latency records identify slow encoder calls, callback invoke addresses and resource destruction. Kernel sampling of the render, encode and completion threads correlates upstream waits.

With `diag=1`, encoding batch end records (type 14, phase 3) store encoding-thread CPU microseconds in field `d`. Compare this with paired start/end wall time to distinguish work from waits. `TUC` reports Turnip BO cache lookups, hits, inserts, evictions and full flushes.

The Darwin backend selects cached-coherent memory only when the kernel advertises `NativeAdrenoParamsOwnedCoherent`, matching its CPU mapping mode. Calibrated timestamps use the native GMU timestamp ABI after a successful monotonic clock probe. DEBUG logs record both capability sources. The local coherent-memory test profile requires `gpu-owned-coherent=1`; device rendering remains to be qualified.

A comparison package can carry the read-only `NativeAdrenoMetal.ds-feedback` marker beside the bundle to enable native feedback with the same executable and kernel arguments; Uke already uses 999 command-line bytes.

Comparison flag files read their first byte: `1` selects the switch and `0` resets it. Packages explicitly replace the value because addon staging retains unlisted Data files.

## iPadOS scheduling and shared compilation

The iPadOS plugin defaults to triple buffering, refresh-relative compositor
wakeups and Core Image kernels. Disable with `ca-triple-buffer=0`,
`ca-free-wakeup=0`, or restore MPS with `ci-mps=1`. Runtime method signatures are
validated and display timing state is stored per display.

The Uke kernel publishes a read-only system shader-cache view beside the plugin.
BackBoard and its worker publish readable cache entries; applications consult this
layer before recompiling and write only their own cache. `gpu-prime-system=0`
restores the original paths. The matching kernel cache-view patch is required.

## Compositor worker scheduling

The render server assigns user-interactive host QoS before each runtime worker reports ready. Submission, completion, pool allocation and retirement use that class. The Darwin fence watcher inherits its requesting thread's QoS and relative priority. Other clients use default scheduling; compiler and cache helpers retain their own policies. `nmb_device_open_with_worker_start` accepts a process-lifetime, thread-safe startup callback that returns promptly. The original open function keeps default scheduling.
