# vertex shader output of draws, all outputs, csv
import os, struct, traceback
import renderdoc as rd
OUT=os.environ["RDC_OUT"]; log=open(os.path.join(OUT,"uv.txt"),"w")
try:
    cap=rd.OpenCaptureFile(); cap.OpenFile(os.environ["RDC_IN"],"",None)
    r=cap.OpenCapture(rd.ReplayOptions(),None); st,c=r if isinstance(r,tuple) else (0,r)
    for e in [int(x) for x in os.environ["RDC_EVENTS"].split(",")]:
        c.SetFrameEvent(e,True)
        p=c.GetPipelineState(); refl=p.GetShaderReflection(rd.ShaderStage.Vertex)
        m=c.GetPostVSData(0,0,rd.MeshDataStage.VSOut)
        d=c.GetBufferData(m.vertexResourceId,m.vertexByteOffset,0)
        n=min(m.numIndices,60)
        ix=list(range(n))
        if m.indexResourceId!=rd.ResourceId.Null():
            b=c.GetBufferData(m.indexResourceId,m.indexByteOffset,n*m.indexByteStride); f={1:'B',2:'H',4:'I'}[m.indexByteStride]; n=len(b)//m.indexByteStride
            ix=struct.unpack('<%d%s'%(n,f),b)
        log.write("event %d stride %d outs %s\n"%(e,m.vertexByteStride,[ (s.varName,s.semanticIdxName,s.compCount) for s in refl.outputSignature]))
        for i in ix:
            o=i*m.vertexByteStride
            if o+m.vertexByteStride>len(d): continue
            v=struct.unpack_from('<%df'%(m.vertexByteStride//4),d,o); log.write("%d "%i+" ".join("%.4f"%x for x in v)+"\n")
    log.write("done\n")
except Exception: log.write("ERROR "+traceback.format_exc())
log.close(); os._exit(0)
