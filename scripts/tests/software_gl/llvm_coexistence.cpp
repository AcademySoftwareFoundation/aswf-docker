// Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
// SPDX-License-Identifier: Apache-2.0

// Uses three LLVM users in one process, in the order given on the command
// line: OSL (compiles a shader with its clang-based compiler, then JITs it),
// OpenVDB AX (JITs and runs an expression), both linked against the image's
// own LLVM, and OSMesa (dlopen()ed: llvmpipe JITs its shaders with whichever
// LLVM that Mesa was built against, ours or the distro's). Checks each one's
// result, so a clash between two LLVMs in one process shows up as a crash,
// an error or a wrong result.
//
// Usage: llvm_coexistence <step> ...
//   osl              compile and JIT an OSL shader group
//   ax               run an OpenVDB AX expression (if built with HAVE_AX)
//   osmesa=<lib>     render with the libOSMesa at <lib>

#include <dlfcn.h>

#include <OSL/oslcomp.h>
#include <OSL/oslexec.h>
#include <OSL/rendererservices.h>
#ifdef HAVE_AX
#    include <openvdb/openvdb.h>
#    include <openvdb_ax/ax.h>
#endif

#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

namespace {

bool
run_osl()
{
    // OSL's compiler preprocesses with libclang-cpp, so this uses our clang
    // libraries as well as LLVM.
    const char* source = "shader coexist(float a = 0.5, output color Cout = 0)\n"
                         "{ Cout = color(sin(a), noise(a), a * 2); }\n";
    OSL::OSLCompiler compiler;
    std::string oso;
    if (!compiler.compile_buffer(source, oso, {}, "/usr/local/share/OSL/shaders/stdosl.h",
                                 "coexist.osl")) {
        std::fprintf(stderr, "osl: compile_buffer failed\n");
        return false;
    }
    OSL::RendererServices renderer;
    OSL::ShadingSystem ss(&renderer);
    // No optimization, so the shader isn't optimized away and LLVM really
    // generates code for it.
    ss.attribute("optimize", 0);
    if (!ss.LoadMemoryCompiledShader("coexist", oso)) {
        std::fprintf(stderr, "osl: LoadMemoryCompiledShader failed\n");
        return false;
    }
    OSL::ShaderGroupRef group = ss.ShaderGroupBegin("coexist_group");
    ss.Shader(*group, "surface", "coexist", "layer1");
    ss.ShaderGroupEnd(*group);
    const char* outputs[] = { "Cout" };
    ss.attribute(group.get(), "renderer_outputs", OSL::TypeDesc(OSL::TypeDesc::STRING, 1), outputs);
    ss.optimize_group(group.get(), nullptr);
    std::string stats = ss.getstats(5);
    // e.g. "    LLVM JIT time: 0.01s"
    bool jitted = stats.find("JIT") != std::string::npos;
    if (!jitted)
        std::fprintf(stderr, "%s\n", stats.c_str());
    std::printf("osl: shader compiled%s\n", jitted ? " and JITed" : ", NOT JITed");
    return jitted;
}

#ifdef HAVE_AX
bool
run_ax()
{
    openvdb::initialize();
    openvdb::ax::initialize();
    openvdb::FloatGrid::Ptr grid = openvdb::FloatGrid::create();
    grid->setName("density");
    const openvdb::Coord xyz(1, 2, 3);
    grid->tree().setValueOn(xyz, 1.0f);
    openvdb::ax::run("@density = @density * 2.0f + 1.0f;", *grid);
    const float value = grid->tree().getValue(xyz);
    std::printf("ax: @density = %g (expected 3)\n", value);
    return value == 3.0f;
}
#endif

// OSMesa, through dlopen(): the mesa package ships no headers.
typedef unsigned int GLenum;
typedef int GLint;
typedef int GLsizei;
typedef unsigned char GLubyte;
typedef void* OSMesaContext;
typedef void (*OSMESAproc)();
const GLenum GL_UNSIGNED_BYTE = 0x1401;
const GLenum GL_RGBA = 0x1908;
const GLenum GL_RENDERER = 0x1F01;
const unsigned int GL_COLOR_BUFFER_BIT = 0x00004000;

bool
run_osmesa(const char* path)
{
    void* lib = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!lib) {
        std::fprintf(stderr, "osmesa: dlopen(%s) failed: %s\n", path, dlerror());
        return false;
    }
    auto createContext = reinterpret_cast<OSMesaContext (*)(GLenum, GLint, GLint, GLint, OSMesaContext)>(
        dlsym(lib, "OSMesaCreateContextExt"));
    auto makeCurrent = reinterpret_cast<unsigned char (*)(OSMesaContext, void*, GLenum, GLsizei, GLsizei)>(
        dlsym(lib, "OSMesaMakeCurrent"));
    auto getProc = reinterpret_cast<OSMESAproc (*)(const char*)>(dlsym(lib, "OSMesaGetProcAddress"));
    if (!createContext || !makeCurrent || !getProc) {
        std::fprintf(stderr, "osmesa: missing OSMesa entry points\n");
        return false;
    }
    OSMesaContext ctx = createContext(GL_RGBA, 0, 0, 0, nullptr);
    const GLsizei size = 8;
    std::vector<GLubyte> buffer(size * size * 4, 0);
    if (!ctx || !makeCurrent(ctx, buffer.data(), GL_UNSIGNED_BYTE, size, size)) {
        std::fprintf(stderr, "osmesa: no context\n");
        return false;
    }
    auto glGetString = reinterpret_cast<const GLubyte* (*)(GLenum)>(getProc("glGetString"));
    auto glClearColor = reinterpret_cast<void (*)(float, float, float, float)>(getProc("glClearColor"));
    auto glClear = reinterpret_cast<void (*)(unsigned int)>(getProc("glClear"));
    auto glFinish = reinterpret_cast<void (*)()>(getProc("glFinish"));
    if (!glGetString || !glClearColor || !glClear || !glFinish) {
        std::fprintf(stderr, "osmesa: missing GL entry points\n");
        return false;
    }
    const char* renderer = reinterpret_cast<const char*>(glGetString(GL_RENDERER));
    glClearColor(1.0f, 0.0f, 1.0f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT);
    glFinish();
    bool ok = renderer && std::strstr(renderer, "llvmpipe");
    for (size_t i = 0; ok && i < buffer.size(); i += 4)
        ok = buffer[i] == 255 && buffer[i + 1] == 0 && buffer[i + 2] == 255 && buffer[i + 3] == 255;
    std::printf("osmesa: %s, GL_RENDERER %s\n", ok ? "rendered" : "WRONG PIXELS OR RENDERER",
                renderer ? renderer : "(null)");
    return ok;
}

}  // namespace

int
main(int argc, char** argv)
{
    if (argc < 2) {
        std::fprintf(stderr, "usage: %s osl|ax|osmesa=<libOSMesa path> ...\n", argv[0]);
        return 2;
    }
    for (int i = 1; i < argc; ++i) {
        const std::string step = argv[i];
        bool ok = false;
        if (step == "osl")
            ok = run_osl();
#ifdef HAVE_AX
        else if (step == "ax")
            ok = run_ax();
#endif
        else if (step.rfind("osmesa=", 0) == 0)
            ok = run_osmesa(step.c_str() + 7);
        else {
            std::fprintf(stderr, "unknown or unavailable step: %s\n", step.c_str());
            return 2;
        }
        if (!ok) {
            std::fprintf(stderr, "step %s FAILED\n", step.c_str());
            return 1;
        }
    }
    std::printf("all steps OK\n");
    return 0;
}
