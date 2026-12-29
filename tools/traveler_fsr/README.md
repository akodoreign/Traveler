# Traveler temporal upscaling

Open **Config → Video Setting → 3D upscaling** on the Windows desktop launcher. **FSR 2 Quality** requests 2.3.4 and **FSR 3 Quality** requests 3.1.6. Both draw the 3D scene at two thirds of the output dimensions and reconstruct it before the game draws the UI. These modes do not generate extra frames.

**Auto** at Normal quality starts at native resolution on 1080p displays. It can supersample with spare rendering time. At a stable reduced resolution, Auto tries FSR 3 and then FSR 2. It keeps the spatial FSR 1 path during initialization and under sustained load. Laptop mode bypasses the add-on. Without the native files, the menu offers the original modes only. Users coming from before 1.01 need one full ZIP download.

## Optional neural detail

On the Windows desktop launcher, open **Config → Video Setting → Neural detail** and choose **High**. The setting starts **Off**. Auto only controls scaling. It never enables neural detail. You can use High with Native or FSR. Compare hair, fabric and wood grain while stationary and in motion. High can emphasize grain and make very thin edges shimmer. Turn it off to recover GPU time.

The [shader](../../_tools/rpgcobo-tool/project/system/shader/travelerdetail.skfx) adapts [Anime4K v4.0 Restore CNN S](https://github.com/bloc97/Anime4K/blob/master/glsl/Restore/Anime4K_Restore_CNN_S.glsl), Git blob `209bfbb6bd31331b09a7090e91f65be6f8b68dcf`. The MIT notice and trained kernels are embedded. This is single-frame neural restoration. It uses no DLSS 5 model, cloud service, extra DLL or runtime download.

TravelerGraphics.sk probes all four shader techniques on desktop contexts with DXT support and engine API level 31 or above. Laptop mode and unsupported contexts hide the option. The effect runs on the full-screen deferred main view with an output height of at least 720 pixels and an internal scene no larger than 3840 × 2160. The menu setting persists in client.json. An unavailable effect leaves the ordinary picture in place.

SK3DRenderPass.sk runs the network after tone mapping and weather, before scaling and the HUD. The last pass limits the predicted RGB correction to nearby colors and uses depth, surface normals and roughness for local shading. It preserves alpha and skips background depth. Two alternating RGBA16F textures and one RGBA8 output use about 40 MiB at 1080p and 158 MiB at 4K, excluding driver overhead.

Run `python -E tools/test_traveler_graphics.py` on Windows. With High enabled, check the field and a battle, change resolution, toggle back to Off, and restart to verify the selected setting. The laptop launcher should bypass a saved High choice.

## Requirements and limits

- The deferred main scene must use a full display viewport from 720p through 3840 × 2160. Other views keep their ordinary renderer.
- Windows x64, Direct3D 12 feature level 12.0 and shader model 6.2, OpenGL 4.3 with external memory and semaphore sharing on Win32, and matching adapter IDs. The add-on checks the active adapter, texture formats and SDK provider. It declines unsupported combinations and returns to spatial scaling. Hardware testing covered a GeForce RTX 5070.
- Reprojection uses camera poses and scene depth. Color changes and depth mismatches reject history. Individual limbs lack separate motion vectors. Fast movement can leave trails. Use Native or FSR 1 if this is distracting.
- Reconstructing and synchronizing the image costs GPU time. A higher frame rate is not guaranteed.

## Implementation and build

TravelerTemporal.sk temporarily offsets the main projection by the AMD sampling phase and restores it before dispatch. The bridge sends a 188-byte request with texture names, dimensions, camera data and a sequence number. A 24-byte reply returns the provider and the following phase. The short control files live in the game’s tmp directory and include the process ID. Each side checks the sequence number at both ends. Texture data stays on the GPU.

The worker uses a shared WGL context, three shared textures and directional fences. A camera or scene change resets history. A change in size or provider prepares a new context. Returning to native mode releases the temporal resources. The add-on rejects an unexpected runtime size or SHA-256 digest before loading AMD code.

1. Use Visual Studio 2022 with the Windows SDK. Obtain [AMD FSR SDK 2.4.0](https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/tree/7539ae8b6568ad29ed78a753404351daf3b5cca7/Kits/FidelityFX).
2. From this folder in an x64 Native Tools prompt run `build.cmd "path\to\Kits\FidelityFX"`. Copy `traveler_fsr.dll` to `_tools/rpgcobo-tool/addon` while the game is closed.
3. Keep the matching signed `amd_fidelityfx_upscaler_dx12.dll` and [AMD notice](../../_tools/rpgcobo-tool/addon/AMD-FSR-NOTICE.txt) beside it. The AMD loader DLL is unnecessary.
4. Run `python -E tools/test_traveler_graphics.py` from the repository root. On supported hardware switch from FSR 3 to FSR 2, Native and back, cross a map edge, try a battle, and exit with FSR 3 active. Check the game log for the selected provider and scene dimensions. Verify the laptop launcher bypasses both modes.

## Release numbering

The updater compares integer builds. Build 462 corresponds to 1.01, 463 to 1.02 and 561 to 2.00. The manifest omits executables and DLLs. Always package the native files with the release.
