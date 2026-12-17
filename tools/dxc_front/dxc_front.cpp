// shadow-nx (2026-12-12): a small dxc.exe for the PC build, over a dxcompiler.dll that has the SPIR-V back end.
//
// The base's copy carries no DXC binaries (app/thirdparty/reblue-XenosRecomp/thirdparty/dxc-bin is git-ignored), and
// the Windows SDK's dxc.exe and dxcompiler.dll are built without SPIR-V ("SPIR-V CodeGen not available"): its dxc.exe
// refuses -spirv in its own option parsing, before any DLL is asked. This front end passes every argument to the
// DLL's IDxcCompiler3::Compile as given, except the three it handles itself, as dxc.exe does:
//   -Fo <file>   the object (DXIL or SPIR-V) as bytes
//   -Fh <file>   the object as a C array (`const unsigned char <name>[] = { 0x.., ... };`)
//   -Vn <name>   the array's name (default g_main)
// The source is the argument that names an existing .hlsl file; #include resolves through the default handler.
// Build (tools/dxc_front/build.bat): clang++ in pc_env.bat's environment, linked to dxc-bin's dxcompiler.lib.
#include <objbase.h>
#include <windows.h>

#include <cstdio>
#include <string>
#include <vector>

#include "dxcapi.h"

static int Fail(const char* what, HRESULT hr) {
  std::fprintf(stderr, "dxc_front: %s failed (0x%08lx)\n", what, static_cast<unsigned long>(hr));
  return 1;
}

static bool WriteAll(const std::wstring& path, const void* data, size_t size) {
  FILE* f = _wfopen(path.c_str(), L"wb");
  if (!f) return false;
  bool ok = std::fwrite(data, 1, size, f) == size;
  return std::fclose(f) == 0 && ok;
}

int wmain(int argc, wchar_t** argv) {
  std::wstring out_obj, out_header, var_name = L"g_main", source;
  std::vector<std::wstring> args;
  for (int i = 1; i < argc; ++i) {
    std::wstring a = argv[i];
    if ((a == L"-Fo" || a == L"-Fh" || a == L"-Vn") && i + 1 < argc) {
      std::wstring v = argv[++i];
      if (a == L"-Fo") out_obj = v;
      else if (a == L"-Fh") out_header = v;
      else var_name = v;
      continue;
    }
    if (a == L"--version" || a == L"-help" || a == L"--help") {
      std::printf("dxc_front (shadow-nx): passes its arguments to dxcompiler.dll's IDxcCompiler3\n");
      return 0;
    }
    if (source.empty() && a.size() > 5 && a[0] != L'-' && _wcsicmp(a.c_str() + a.size() - 5, L".hlsl") == 0 &&
        GetFileAttributesW(a.c_str()) != INVALID_FILE_ATTRIBUTES)
      source = a;
    args.push_back(a);
  }
  if (source.empty()) {
    std::fprintf(stderr, "dxc_front: no .hlsl source among the arguments\n");
    return 1;
  }

  IDxcUtils* utils = nullptr;
  IDxcCompiler3* compiler = nullptr;
  HRESULT hr = DxcCreateInstance(CLSID_DxcUtils, IID_PPV_ARGS(&utils));
  if (FAILED(hr)) return Fail("DxcCreateInstance(DxcUtils)", hr);
  hr = DxcCreateInstance(CLSID_DxcCompiler, IID_PPV_ARGS(&compiler));
  if (FAILED(hr)) return Fail("DxcCreateInstance(DxcCompiler)", hr);
  IDxcIncludeHandler* include = nullptr;
  hr = utils->CreateDefaultIncludeHandler(&include);
  if (FAILED(hr)) return Fail("CreateDefaultIncludeHandler", hr);
  IDxcBlobEncoding* text = nullptr;
  hr = utils->LoadFile(source.c_str(), nullptr, &text);
  if (FAILED(hr)) return Fail("LoadFile", hr);

  DxcBuffer buffer = {text->GetBufferPointer(), text->GetBufferSize(), DXC_CP_ACP};
  std::vector<LPCWSTR> argp;
  for (auto& a : args) argp.push_back(a.c_str());
  IDxcResult* result = nullptr;
  hr = compiler->Compile(&buffer, argp.data(), static_cast<UINT32>(argp.size()), include, IID_PPV_ARGS(&result));
  if (FAILED(hr)) return Fail("Compile", hr);

  IDxcBlobUtf8* errors = nullptr;
  if (SUCCEEDED(result->GetOutput(DXC_OUT_ERRORS, IID_PPV_ARGS(&errors), nullptr)) && errors &&
      errors->GetStringLength() > 0)
    std::fwrite(errors->GetStringPointer(), 1, errors->GetStringLength(), stderr);
  HRESULT status = S_OK;
  result->GetStatus(&status);
  if (FAILED(status)) {
    std::fprintf(stderr, "dxc_front: compilation failed\n");
    return 1;
  }
  IDxcBlob* object = nullptr;
  hr = result->GetOutput(DXC_OUT_OBJECT, IID_PPV_ARGS(&object), nullptr);
  if (FAILED(hr) || !object) return Fail("GetOutput(object)", hr);
  const auto* bytes = static_cast<const unsigned char*>(object->GetBufferPointer());
  size_t size = object->GetBufferSize();

  if (!out_obj.empty() && !WriteAll(out_obj, bytes, size)) {
    std::fprintf(stderr, "dxc_front: cannot write the object\n");
    return 1;
  }
  if (!out_header.empty()) {
    std::string h = "const unsigned char ";
    for (wchar_t c : var_name) h += static_cast<char>(c);
    h += "[] = {\n";
    char hex[8];
    for (size_t i = 0; i < size; ++i) {
      if (i % 12 == 0) h += "  ";
      std::snprintf(hex, sizeof(hex), "0x%02x", bytes[i]);
      h += hex;
      if (i + 1 < size) h += (i % 12 == 11) ? ",\n" : ", ";
    }
    h += "\n};\n";
    if (!WriteAll(out_header, h.data(), h.size())) {
      std::fprintf(stderr, "dxc_front: cannot write the header\n");
      return 1;
    }
  }
  return 0;
}
