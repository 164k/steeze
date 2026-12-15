import struct,json,base64
b=open('out/skier.glb','rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);open('pub/skier.json','w').write(json.dumps({"gltf":j,"bin":base64.b64encode(b[28+n:]).decode()},separators=(',',':')))
