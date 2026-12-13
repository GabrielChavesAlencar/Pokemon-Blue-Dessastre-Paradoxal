require_relative "../../scripts/regions/GalarRoute01HiddenRoll"
G=BlueGalarHiddenRoll
SHA="f"*64
def ok(x)
  raise "hidden method fixture failed at #{caller_locations(1,1).first.lineno}" unless x
end
def selector(seq,allow,rate=75_000)
  probe=Object.new
  cache={}
  seq=seq.dup
  c=G.const_get(:Selector).new(SHA,rate,proc{|p|p.equal?(probe) ? cache[:t] : nil},allow,proc{|n|seq.shift})
  build=proc do |n,**kw|
    cache[:t]={method: :native_step,revision:SHA,serial:n,map:7011,from:[19,5],to:[19,6],live_event:false}.merge(kw)
  end
  [c,probe,build,seq]
end
ok(!G.active)
d,p,frame,rolls=selector([1,0,0,0,99,3,80_000],proc{|_,_,r,_|!r})
frame.call(1,method: :native_turn)
ok(d.choose!(p,:sword,repel:false).nil? && rolls.length==7)
frame.call(1,from:[1,1],to:[1,2])
ok(d.choose!(p,:sword,repel:false).nil? && rolls.length==7)
frame.call(1,live_event:true)
ok(d.choose!(p,:sword,repel:false).nil? && rolls.length==7)
frame.call(1)
out=d.choose!(p,:sword,repel:false)
ok(out.values_at(:method,:species,:level)==[:hidden_grass,:SKWOVET,2] && out[:producer_proof].equal?(p))
ok(d.choose!(p,:sword,repel:false).nil? && rolls.length==4)
frame.call(2)
ok(d.choose!(p,:shield,repel:true).nil? && rolls.length==1)
ok(d.choose!(p,:shield,repel:false).nil? && rolls.length==1)
frame.call(3)
ok(d.choose!(p,:sword,repel:false).nil? && rolls.empty?)
actual=Hash.new(0)
100.times do |r|
  m,p,f,_=selector([0,r,3],proc{|*|true})
  f.call(1)
  got=m.choose!(p,:sword,repel:false)
  ok(got[:level]==5)
  actual[got[:species]]+=1
end
ok(actual==G::WEIGHTS)
puts "MAPID_GALAR_R01_HIDDEN_ROLL_OK verified_weight_results=100 one_use=true turn_or_event_denied=true repel_preserved=true fixture_only=true"
