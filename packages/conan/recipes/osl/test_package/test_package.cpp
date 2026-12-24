// Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
// SPDX-License-Identifier: MIT

// Compiles a small shader to OSL bytecode in memory with liboslcomp, then reads
// its parameters back with liboslquery. This exercises the compiler (including
// its preprocessor and stdosl.h) without executing shaders, so no LLVM JIT or
// CUDA is involved.

#include <OSL/oslcomp.h>
#include <OSL/oslquery.h>
#include <OSL/oslversion.h>

#include <cstdio>
#include <string>
#include <vector>

static const char* shader_source = R"(
shader test_package(float Kd = 0.5, color Cs = color(1, 0, 0), output color Cout = 0)
{
    Cout = Kd * Cs;
}
)";

int main(int argc, char** argv)
{
    std::printf("OSL %s\n", OSL_LIBRARY_VERSION_STRING);

    const std::string stdoslpath = argc > 1 ? argv[1] : "";
    std::string oso;
    OSL::OSLCompiler compiler;
    if (!compiler.compile_buffer(shader_source, oso, std::vector<std::string>(), stdoslpath,
                                 "test_package.osl")) {
        std::fprintf(stderr, "OSL: compiling the test shader failed\n");
        return 1;
    }

    OSL::OSLQuery query;
    if (!query.open_bytecode(oso)) {
        std::fprintf(stderr, "OSL: querying the compiled shader failed: %s\n", query.geterror().c_str());
        return 1;
    }
    std::printf("shader %s %s, %d parameters:\n", query.shadertype().c_str(), query.shadername().c_str(),
                static_cast<int>(query.nparams()));
    for (size_t i = 0; i < query.nparams(); ++i) {
        const OSL::OSLQuery::Parameter* param = query.getparam(i);
        std::printf("  %s%s %s\n", param->isoutput ? "output " : "", param->type.c_str(),
                    param->name.c_str());
    }
    return query.shadername() == "test_package" && query.nparams() == 3 ? 0 : 1;
}
