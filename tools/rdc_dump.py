# dmc4-nx (2026-12-18): whole textures of a capture at given events, raw, for numpy (run inside qrenderdoc).
#   RDC_IN = capture, RDC_OUT = folder; RDC_DUMPS = "event:resource;event:resource;..." -> e<event>_r<resource>.bin
#   and dump.txt (size, format, bytes). The texture's state after that event.
import os
import traceback

import renderdoc as rd

OUT = os.environ["RDC_OUT"]
log = open(os.path.join(OUT, "dump.txt"), "w")
try:
    cap = rd.OpenCaptureFile()
    if cap.OpenFile(os.environ["RDC_IN"], "", None) != rd.ResultCode.Succeeded:
        raise RuntimeError("open file")
    result = cap.OpenCapture(rd.ReplayOptions(), None)
    status, controller = result if isinstance(result, tuple) else (rd.ResultCode.Succeeded, result)
    textures = {int(t.resourceId): t for t in controller.GetTextures()}
    last = None
    for item in os.environ["RDC_DUMPS"].split(";"):
        if not item:
            continue
        event, resource = [int(v) for v in item.split(":")]
        if event != last:
            controller.SetFrameEvent(event, True)
            last = event
        t = textures.get(resource)
        if not t:
            log.write("%s no such texture\n" % item)
            continue
        data = controller.GetTextureData(t.resourceId, rd.Subresource(0, 0, 0))
        open(os.path.join(OUT, "e%d_r%d.bin" % (event, resource)), "wb").write(data)
        log.write("e%d_r%d %dx%d %s %d bytes\n" % (event, resource, t.width, t.height, t.format.Name(), len(data)))
        log.flush()
    controller.Shutdown()
    cap.Shutdown()
    log.write("done\n")
except Exception:
    log.write("ERROR " + traceback.format_exc())
log.close()
os._exit(0)
