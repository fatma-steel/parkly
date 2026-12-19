import json,struct,numpy as np
b=open(r"C:\Users\ugurr\Documents\vytsSao\models\arrow.glb","rb").read(); n,t=struct.unpack_from("<I4s",b,12); j=json.loads(b[20:20+n].decode().rstrip(chr(0)))
a=j["accessors"][0]; bv=j["bufferViews"][a["bufferView"]]; off=20+n; _,_=struct.unpack_from("<I4s",b,12); off2=12+8+n; # bin chunk offset
o2=struct.unpack_from("<I4s",b,12+8+n)
print(a,bv)
