require_relative "paldea_a03n_physical_prologue"
draft=PaldeaA03nPhysicalIntro
order=draft::Order.new
played=[]
raise "outdoor choice skipped indoor sequence" if order.accept(456,[8000,27,18,4]) { raise "unexpected action" }
raise "wrong facing accepted" if order.accept(451,[8027,22,9,2]) { raise "unexpected action" }
raise "foreign region accepted" if order.accept(451,[282,22,9,8]) { raise "unexpected action" }
begin
  order.accept(451,[8027,22,9,8]) { raise "dialog interrupted" }
rescue RuntimeError => e
  raise unless e.message=="dialog interrupted"
end
raise "failed scene consumed route" unless order.next_id==451
[[451,[8027,22,9,8]],[452,[8027,22,17,8]],[453,[8027,9,6,8]],
 [454,[8000,13,12,4]],[455,[8000,13,12,6]],[456,[8000,27,18,4]]].each do |id,pose|
  raise "field introduction rejected" unless order.accept(id,pose) { played << id }
  raise "scene replay accepted" if order.accept(id,pose) { raise "unexpected repeated action" }
end
raise "intro has extra or missing state" unless played==[451,452,453,454,455,456] && order.next_id.nil? && order.index==6
puts "MAPID_PALDEA_A03N_PHYSICAL_PROLOGUE_EPHEMERAL_ORDER_OK"
