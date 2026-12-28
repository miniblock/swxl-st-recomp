# Third-party notices

The MIT License in this repository covers only its original code. It does not cover the games, their content, or third-party work.

## ps2-native-recomp

`static-recomp/source/runtime.patch` modifies [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) and contains parts of its source.

```text
MIT License

Copyright (c) 2026 Samir Nuri
Copyright (c) 2026 exoteric33

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## HD interface (`sw_hd_gui_elements.zip`)

This ZIP is offered apart from the source code. It holds pictures only, and no font files.

- Dialogue letters and names are drawn with Libre Franklin, under the SIL Open Font License. A copy of the license is inside the ZIP.
- Menu labels are redrawn with typefaces close to the originals. Their colors are taken from the player's own discs.
- Button icons were made with AI.

## Installer (`Samurai.Warriors.Setup.exe`)

The installer in Releases carries no game data. It builds the games from the player's own discs with these tools and libraries:

| Component | License |
|---|---|
| [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp), modified | MIT, above |
| [LLVM](https://llvm.org), from [llvm-mingw](https://github.com/mstorsjo/llvm-mingw), with the MinGW-w64 runtime | Apache 2.0 with LLVM exceptions, and the MinGW-w64 licenses. Copies are in `bin/compiler` after installing |
| [SDL2](https://www.libsdl.org) | zlib |
| [wgpu-native](https://github.com/gfx-rs/wgpu-native) | MIT or Apache 2.0 |
| [DirectX Shader Compiler](https://github.com/microsoft/DirectXShaderCompiler) | University of Illinois/NCSA (LLVM), MIT, and Microsoft terms for `dxil.dll` |
| [Real-ESRGAN ncnn Vulkan](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan) and [ncnn](https://github.com/Tencent/ncnn) | MIT and BSD 3-Clause |
| [UltraMix Balanced 4x](https://openmodeldb.info) by Kim2091, converted by [Upscayl](https://github.com/upscayl/upscayl) | CC BY-NC-SA 4.0: **not for commercial use** |

The 16:9 picture uses the widescreen patches by **ElHecht**, from [PCSX2 patches](https://github.com/PCSX2/pcsx2_patches). The licenses of the HD texture tools are in `bin/upscaler/LICENSES.txt` after installing.

## Not in the source code

These were used during development and are **not** in this repository: game discs and data, HD and upscaled textures, fonts, artwork, the ElHecht widescreen patches, the UltraMix Balanced model, and the text headers generated from fonts.
