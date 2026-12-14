require "digest"
require "json"
require_relative "../qa/mapid_lab/galar_rail_engine_envelope"
out=BlueGalarRailEngineEnvelope
def check(v,s);raise s unless v;end
["","abc","x"*55,"x"*56,"x"*64,"x"*4097,(0..255).to_a.pack("C*")*800].each do |x|
  check(out.sha256(x)==Digest::SHA256.hexdigest(x),"embedded SHA mismatch")
end
examples=[
  ' [null,true,false,0,-9,{"cidade":"Cerimônia","grupos":[7000,7012]}] ',
  '{"escapes":"\\u00e7\\ud83d\\ude80","a":"\\t\\n\\r\\b\\f\"\\/"}',
  '{"asset":"Graphics/Tilesets/Galar.png","record":["sword",false,7001,{"zero":0}]}'
]
examples.each do |raw|
  reference=JSON.parse(raw)
  check(reference==out.parse(raw),"embedded parser mismatch")
  check(JSON.generate(reference)==out.generate(reference),"embedded writer mismatch")
end
check(out.file_sha256(__FILE__)==Digest::SHA256.file(__FILE__).hexdigest,"embedded file digest mismatch")
bad=['{"dup":1,"dup":2}','{"dup":1,"\\u0064up":2}','[01]','[1.0]','[1e2]','[2,]','{"x":true,}',
     'false false','"\\ud800"','"\\udc00"',"\"\xff\"".b,'['*28+'0'+']'*28,'x'*262145]
bad.each do |raw|
  begin
    out.parse(raw)
    raise "accepted invalid envelope #{raw.byteslice(0,80).inspect}"
  rescue ArgumentError
  end
end
puts "MAPID_GALAR_G02_EMBEDDED_ENVELOPE_OK sha_vectors=7 json_valid=3 rejected=13 native=false"
