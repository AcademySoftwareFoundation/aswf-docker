// Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
// SPDX-License-Identifier: Apache-2.0

// Creates an off-screen OpenGL context through EGL, without an X server (as
// OpenColorIO's GPU tests do), and prints the EGL vendor and the OpenGL
// renderer, e.g. "llvmpipe (LLVM 22.1.8, 256 bits)" with Mesa. Uses Mesa's
// surfaceless platform when available, else the default display. Exits 1 if
// any step fails.

#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GL/gl.h>
#include <stdio.h>

static int fail(const char* step)
{
    printf("%s failed (EGL error 0x%x)\n", step, eglGetError());
    return 1;
}

int main(void)
{
    EGLDisplay display = EGL_NO_DISPLAY;
    PFNEGLGETPLATFORMDISPLAYEXTPROC get_platform_display
        = (PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
    if (get_platform_display)
        display = get_platform_display(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, NULL);
    if (display == EGL_NO_DISPLAY)
        display = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    EGLint major, minor;
    if (display == EGL_NO_DISPLAY || !eglInitialize(display, &major, &minor))
        return fail("eglInitialize");
    printf("EGL %d.%d vendor: %s\n", major, minor, eglQueryString(display, EGL_VENDOR));

    if (!eglBindAPI(EGL_OPENGL_API))
        return fail("eglBindAPI");
    const EGLint config_attribs[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE,
                                      EGL_OPENGL_BIT, EGL_NONE };
    EGLConfig config;
    EGLint count;
    if (!eglChooseConfig(display, config_attribs, &config, 1, &count) || count < 1)
        return fail("eglChooseConfig");
    const EGLint pbuffer_attribs[] = { EGL_WIDTH, 16, EGL_HEIGHT, 16, EGL_NONE };
    EGLSurface surface = eglCreatePbufferSurface(display, config, pbuffer_attribs);
    if (surface == EGL_NO_SURFACE)
        return fail("eglCreatePbufferSurface");
    EGLContext context = eglCreateContext(display, config, EGL_NO_CONTEXT, NULL);
    if (context == EGL_NO_CONTEXT)
        return fail("eglCreateContext");
    if (!eglMakeCurrent(display, surface, surface, context))
        return fail("eglMakeCurrent");

    const GLubyte* renderer = glGetString(GL_RENDERER);
    printf("OpenGL renderer: %s\n", renderer ? (const char*)renderer : "none");

    eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
    eglDestroyContext(display, context);
    eglDestroySurface(display, surface);
    eglTerminate(display);
    return renderer ? 0 : 1;
}
