// dmc4-nx (2026-12-18): what an emulator without a loader allows for the guest memory window (guest_memory_switch.cpp).
// Each call on its own, with its result: which take the pseudo-handle, whether a real handle to this process can be had,
// and whether one backing can be mapped at several addresses. Writes /switch/gm_probe.log and the debug output.
// Build: tools/probes/build_gm_probe.sh <out folder>
#include <malloc.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <switch.h>

static FILE* g_log;
static void P(const char* fmt, ...) {
    char b[512];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(b, sizeof b - 1, fmt, ap);
    va_end(ap);
    if (n < 0) return;
    if (n > (int)sizeof b - 2) n = sizeof b - 2;
    svcOutputDebugString(b, n);
    if (g_log) { fwrite(b, 1, n, g_log); fputc('\n', g_log); fflush(g_log); }
}

#define SZ 0x200000ull

// ---- the handle exchange -------------------------------------------------------------------------------------------
typedef struct { Handle server; Result rc, rc2; s32 idx; u32 words[16]; } Srv;
static void ServerMain(void* a) {
    Srv* s = a;
    u32* tls = (u32*)armGetTls();
    for (int i = 0; i < 64; i++) tls[i] = 0;
    s->rc = svcReplyAndReceive(&s->idx, &s->server, 1, INVALID_HANDLE, 2000000000ull);
    for (int i = 0; i < 16; i++) s->words[i] = ((volatile u32*)tls)[i];
    tls[0] = 0; tls[1] = 0;
    s32 idx = 0;
    s->rc2 = svcReplyAndReceive(&idx, &s->server, 0, s->server, 0);
}

static Handle Exchange(const char* what, u32 w0, u32 w1, u32 w2, Handle h, int core) {
    Handle server = 0, client = 0;
    Result rc = svcCreateSession(&server, &client, false, 0);
    if (R_FAILED(rc)) { P("exchange %s: create session %08x", what, rc); return 0; }
    Srv s; memset(&s, 0, sizeof s); s.server = server; s.rc = s.rc2 = 0xFFFFFFFF;
    Thread t;
    rc = threadCreate(&t, ServerMain, &s, NULL, 0x4000, 0x2C, core);
    Result rs = threadStart(&t);
    svcSleepThread(50000000);  // the server waits first
    u32* tls = (u32*)armGetTls();
    for (int i = 0; i < 16; i++) tls[i] = 0;
    tls[0] = w0; tls[1] = w1; tls[2] = w2; tls[3] = h;
    Result rq = svcSendSyncRequest(client);
    svcCloseHandle(client);
    threadWaitForExit(&t);
    threadClose(&t);
    svcCloseHandle(server);
    P("exchange %s: thread %08x %08x, send %08x, receive %08x idx %d, reply %08x", what, rc, rs, rq, s.rc, s.idx, s.rc2);
    P("  received %08x %08x %08x %08x  %08x %08x %08x %08x", s.words[0], s.words[1], s.words[2], s.words[3], s.words[4],
      s.words[5], s.words[6], s.words[7]);
    return s.words[3];
}

// ---- the window: one backing, a code alias, several views -------------------------------------------------------------
static void Window(const char* what, Handle proc) {
    u8* back = memalign(SZ, SZ);
    if (!back) { P("%s: no backing", what); return; }
    memset(back, 0, SZ);
    virtmemLock();
    void* shadow = virtmemFindCodeMemory(SZ, SZ);
    Result rc = svcMapProcessCodeMemory(proc, (u64)shadow, (u64)back, SZ);
    virtmemUnlock();
    P("%s: MapProcessCodeMemory %08x (alias %p)", what, rc, shadow);
    if (R_FAILED(rc)) { free(back); return; }
    rc = svcSetProcessMemoryPermission(proc, (u64)shadow, SZ, Perm_Rw);
    P("%s: SetProcessMemoryPermission RW %08x", what, rc);
    volatile u32* v[5] = {0};
    for (int i = 0; i < 5; i++) {
        virtmemLock();
        void* at = virtmemFindAslr(SZ, SZ);
        rc = svcMapProcessMemory(at, proc, (u64)shadow, SZ);
        virtmemUnlock();
        P("%s: MapProcessMemory view %d %08x (%p)", what, i, rc, at);
        if (R_SUCCEEDED(rc)) v[i] = at;
    }
    if (v[0] && v[4]) { v[0][5] = 0x12345678; P("%s: written in view 0, read in view 4: %08x", what, v[4][5]); }
    for (int i = 0; i < 5; i++)
        if (v[i]) svcUnmapProcessMemory((void*)v[i], proc, (u64)shadow, SZ);
    svcUnmapProcessCodeMemory(proc, (u64)shadow, (u64)back, SZ);
}

int main(int argc, char** argv) {
    g_log = fopen("sdmc:/switch/gm_probe.log", "w");
    P("own handle from the loader %08x, argc %d", envGetOwnProcessHandle(), argc);

    u64 v = 0;
    Result rc = svcGetProcessId(&v, CUR_PROCESS_HANDLE);
    P("GetProcessId(pseudo) %08x pid %lu", rc, v);
    Window("pseudo", CUR_PROCESS_HANDLE);
    {   // each process call on its own with the pseudo-handle, on addresses that are wrong: a handle error comes first
        P("pseudo, SetProcessMemoryPermission alone %08x", svcSetProcessMemoryPermission(CUR_PROCESS_HANDLE, 0x1000, 0x1000, Perm_Rw));
        P("pseudo, MapProcessMemory alone %08x", svcMapProcessMemory((void*)0x1000, CUR_PROCESS_HANDLE, 0x1000, 0x1000));
    }

    // HIPC: word0 type 4; word1 bit 31 = special header; word2 bits 1..4 = copied handles
    Handle h = Exchange("copy, type 4", 4, 0x80000000u, 1u << 1, CUR_PROCESS_HANDLE, -2);
    Handle h2 = Exchange("copy, type 0", 0, 0x80000000u, 1u << 1, CUR_PROCESS_HANDLE, 1);
    Exchange("copy of the thread's handle", 4, 0x80000000u, 1u << 1, threadGetSelf()->handle, -2);
    if (!h) h = h2;
    if (h) { rc = svcGetProcessId(&v, h); P("GetProcessId(%08x) %08x pid %lu", h, rc, v); Window("exchanged", h); }

    // a handle to this process that is already in the table
    int live = 0;
    for (u32 idx = 0; idx < 64; idx++)
        for (u32 id = 1; id < 64; id++) {
            u64 a = 0;
            const Handle t = (id << 15) | idx;
            if (R_SUCCEEDED(svcGetInfo(&a, InfoType_AliasRegionAddress, t, 0)) && live++ < 8) P("handle %08x answers GetInfo as a process", t);
        }
    P("handles that are a process: %d", live);

    // other ways to the same memory at a second address
    {
        u8* back = memalign(SZ, SZ); memset(back, 0, SZ);
        Handle cm = 0;
        rc = svcCreateCodeMemory(&cm, back, SZ);
        P("CreateCodeMemory %08x", rc);
        if (R_SUCCEEDED(rc)) {
            virtmemLock(); void* a = virtmemFindCodeMemory(SZ, SZ);
            rc = svcControlCodeMemory(cm, CodeMapOperation_MapOwner, a, SZ, Perm_Rw); virtmemUnlock();
            P("  map owner RW %08x", rc);
            virtmemLock(); void* b = virtmemFindCodeMemory(SZ, SZ);
            Result r2 = svcControlCodeMemory(cm, CodeMapOperation_MapOwner, b, SZ, Perm_Rw); virtmemUnlock();
            P("  map owner a second time %08x", r2);
            virtmemLock(); void* c = virtmemFindCodeMemory(SZ, SZ);
            Result r3 = svcControlCodeMemory(cm, CodeMapOperation_MapSlave, c, SZ, Perm_R); virtmemUnlock();
            P("  map slave R %08x", r3);
            if (R_SUCCEEDED(rc) && R_SUCCEEDED(r3)) { ((volatile u32*)a)[3] = 0xABCD; P("  owner -> slave %08x", ((volatile u32*)c)[3]); }
        }
    }
    {
        u8* back = memalign(SZ, SZ);
        for (int i = 0; i < 3; i++) {
            virtmemLock(); void* a = virtmemFindStack(SZ, 0x4000);
            rc = svcMapMemory(a, back, SZ); virtmemUnlock();
            P("MapMemory (stack mirror) %d %08x", i, rc);
        }
    }
    {
        u8* back = memalign(SZ, SZ); Handle tm = 0;
        rc = svcCreateTransferMemory(&tm, back, SZ, Perm_Rw);
        P("CreateTransferMemory RW %08x", rc);
        for (int i = 0; i < 2 && R_SUCCEEDED(rc); i++) {
            virtmemLock(); void* a = virtmemFindAslr(SZ, 0x1000);
            Result r = svcMapTransferMemory(tm, a, SZ, Perm_Rw); virtmemUnlock();
            P("  map %d %08x", i, r);
        }
    }
    P("probe done");
    if (g_log) fclose(g_log);
    return 0;
}
