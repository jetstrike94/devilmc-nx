# dmc4-nx (2026-12-18): texels of row 0 of the targets and textures of chosen events (RDC_EVENTS, comma list), and with
# RDC_DIS=1 the pixel shader (run by tools/rdc_run.ps1, as rdc_passes.py). For small lookup tables.
import os, struct, traceback
import renderdoc as rd
IN=os.environ["RDC_IN"]; OUT=os.environ["RDC_OUT"]; EV=[int(x) for x in os.environ["RDC_EVENTS"].split(",")]
os.makedirs(OUT, exist_ok=True)
f=open(os.path.join(OUT,"lut.txt"),"w")
def work(c):
    try:
        tex={int(t.resourceId):t for t in c.GetTextures()}
        for ev in EV:
            c.SetFrameEvent(ev,True); st=c.GetPipelineState()
            f.write("event %d\n"%ev)
            ids=[o.resource if hasattr(o,'resource') else o.resourceId for o in st.GetOutputTargets()]
            ros=st.GetReadOnlyResources(rd.ShaderStage.Pixel)
            for r in ros:
                d=getattr(r,'descriptor',None); ids.append(d.resource if d else r.resources[0].resourceId)
            seen=set()
            for i in ids:
                k=int(i)
                if not k or k in seen or k not in tex: continue
                seen.add(k); t=tex[k]; raw=c.GetTextureData(i, rd.Subresource(0,0,0)); n=len(raw)//(t.width*t.height)
                row=[]
                for x in range(0,min(t.width,320),16 if t.width<=320 else 64):
                    b=raw[x*n:x*n+n]
                    row.append(tuple(struct.unpack('<%dH'%(n//2),b)) if n==8 else tuple(b))
                f.write(" tex %d %dx%d %s\n  %s\n"%(k,t.width,t.height,t.format.Name(),row))
            refl=st.GetShaderReflection(rd.ShaderStage.Pixel)
            tg=c.GetDisassemblyTargets(True)
            f.write(" targets %s\n"%list(tg))
            if os.environ.get("RDC_DIS")=="1": f.write(c.DisassembleShader(st.GetGraphicsPipelineObject(),refl,tg[0])[:60000]+"\n")
    except Exception: f.write(traceback.format_exc())
try:
    cap=rd.OpenCaptureFile(); cap.OpenFile(IN,'',None); r,c=cap.OpenCapture(rd.ReplayOptions(),None)
    work(c); c.Shutdown(); cap.Shutdown()
except Exception: f.write(traceback.format_exc())
f.write("done\n"); f.close(); os._exit(0)
