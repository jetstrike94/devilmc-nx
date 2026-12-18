# dmc4-nx (2026-12-18): the embedded thumbnail of every capture in a folder (run inside qrenderdoc, no replay: no GPU work).
#   RDC_IN: one capture of the folder (tools/rdc_run.ps1 needs a file), RDC_OUT: where thumb_<name>.jpg go
import glob, os, traceback
import renderdoc as rd
OUT = os.environ["RDC_OUT"]
log = open(os.path.join(OUT, "thumbs.txt"), "w")
try:
    for p in sorted(glob.glob(os.path.join(os.path.dirname(os.environ["RDC_IN"]), "*.rdc"))):
        c = rd.OpenCaptureFile()
        r = c.OpenFile(p, "", None)
        t = c.GetThumbnail(rd.FileType.JPG, 960)
        n = os.path.splitext(os.path.basename(p))[0]
        open(os.path.join(OUT, "thumb_%s.jpg" % n), "wb").write(t.data)
        log.write("%s %s %dx%d %d bytes\n" % (n, r, t.width, t.height, len(t.data)))
        c.Shutdown()
except Exception:
    log.write(traceback.format_exc())
log.write("done\n")
log.close()
os._exit(0)
