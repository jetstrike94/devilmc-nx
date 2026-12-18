# dmc4-nx (2026-12-18): every action of a RenderDoc capture in order, with the clears' colours and depths (run inside qrenderdoc by
# tools/rdc_run.ps1). RDC_IN = capture, RDC_OUT = folder for actions.txt. Draws in a row into the same targets are one line.
import os
import traceback

import renderdoc as rd

IN = os.environ.get("RDC_IN")
OUT = os.environ.get("RDC_OUT")
log = open(os.path.join(OUT, "actions.txt"), "w")


def say(*parts):
    log.write(" ".join(str(p) for p in parts) + "\n")
    log.flush()


def flatten(actions, out):
    for a in actions:
        out.append(a)
        flatten(a.children, out)
    return out


def text(o, depth=0):
    """A structured object's leaves, short."""
    if depth > 9:
        return "..."
    n = o.NumChildren()
    if n == 0:
        try:
            return "%s=%s" % (o.name, o.AsString() if o.type.basetype in (rd.SDBasic.String, rd.SDBasic.Enum) else
                              round(o.AsFloat(), 5) if o.type.basetype == rd.SDBasic.Float else
                              int(o.AsResourceId()) if o.type.basetype == rd.SDBasic.Resource else o.AsInt())
        except Exception:
            return o.name
    return "%s{%s}" % (o.name, " ".join(text(o.GetChild(i), depth + 1) for i in range(min(n, 8))))


try:
    cap = rd.OpenCaptureFile()
    if cap.OpenFile(IN, "", None) != rd.ResultCode.Succeeded:
        raise RuntimeError("open file")
    result = cap.OpenCapture(rd.ReplayOptions(), None)
    status, controller = result if isinstance(result, tuple) else (rd.ResultCode.Succeeded, result)
    sfile = controller.GetStructuredFile()
    textures = {t.resourceId: t for t in controller.GetTextures()}

    def name(r):
        t = textures.get(r)
        return "%d(%dx%d %s)" % (int(r), t.width, t.height, t.format.Name()) if t else str(int(r))

    run = None
    for a in flatten(controller.GetRootActions(), []):
        if a.flags & rd.ActionFlags.Drawcall:
            key = ([name(o) for o in a.outputs if o != rd.ResourceId.Null()], name(a.depthOut))
            if run and run[0] == key:
                run[2] = a.eventId
                run[3] += 1
                continue
            if run:
                say("draws", run[1], "-", run[2], run[3], run[0][0], "depth", run[0][1])
            run = [key, a.eventId, a.eventId, 1]
            continue
        if run:
            say("draws", run[1], "-", run[2], run[3], run[0][0], "depth", run[0][1])
            run = None
        line = a.GetName(sfile)
        if a.flags & rd.ActionFlags.Clear:
            chunk = sfile.chunks[a.events[-1].chunkIndex]
            line += " | " + " ".join(text(chunk.GetChild(i)) for i in range(1, chunk.NumChildren()))
        elif a.flags & (rd.ActionFlags.Copy | rd.ActionFlags.Resolve):
            line += " | %s -> %s" % (name(a.copySource), name(a.copyDestination))
        say(a.eventId, line[:700], "| out", [name(o) for o in a.outputs if o != rd.ResourceId.Null()], "depth", name(a.depthOut))
    if run:
        say("draws", run[1], "-", run[2], run[3], run[0][0], "depth", run[0][1])
    controller.Shutdown()
    cap.Shutdown()
    say("done")
except Exception:
    say("ERROR", traceback.format_exc())
log.close()
os._exit(0)
