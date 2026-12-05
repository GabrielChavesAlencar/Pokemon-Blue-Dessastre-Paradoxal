# Simulate the embedded runtime: any standard library dependency is an error.
module Kernel
  def require(name)
    raise LoadError, "stdlib disabled in this QA run: #{name}"
  end
end
module BlueGalarBedeFieldProbe
  def self.need(v,msg)
    raise ArgumentError,msg unless v
  end
end
load File.join(__dir__,"galar_b03_bede_runtime_data.rb")
p=BlueBedeRuntimeData
raw=STDIN.binmode.read
data=p.read_expectations(raw)
raise "flag list, type or move number differs" unless data["moves"]["POUND"]["flags"]==["CanProtect","Sound"] &&
  data["moves"]["POUND"]["type"]=="NORMAL" && data["moves"]["POUND"]["power"]==40
bad=[raw+"X",raw.sub("BLUE-BEDE-1","bogus"),raw.sub("MOVE\tROUND","MOVE\tPOUND"),
     raw.sub("GOTHITA\t15","GOTHITA\tabc"),raw.sub("CanProtect,Sound","CanProtect,CanProtect"),
     raw.sub("Disarming Voice","Disarming\r Voice"),raw.sub("CONFUSION\nMON","UNKNOWN\nMON")]
# Alter a known party move sequence independently of its move descriptor row.
bad[-1]=raw.sub("ENDEAVOR,CONFUSION\nMON","ENDEAVOR,INVALID\nMON")
bad.each do |bad_raw|
  raise "negative challenge malformed" if bad_raw==raw
  begin
    p.read_expectations(bad_raw)
    raise "malformed record was accepted"
  rescue ArgumentError
  end
end
warn "BEDE_WIRE_PREFLIGHT_OK cases=8 require=disabled"
STDOUT.binmode.write(p.result("0123456789abcdef01234567",data.fetch("party"),[80,80]))
