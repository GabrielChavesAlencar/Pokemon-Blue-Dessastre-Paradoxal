# frozen_string_literal: true

require "json"
require_relative "alola_first_hau_gate"

def equal(expected, value)
  raise "expected #{expected.inspect}, got #{value.inspect}" unless expected==value
end

AP=AlolaFirstHauGate::APPROACH
def gift(starter,edition)
  {"key"=>AlolaStarterTransaction::RECEIPT_KEY,"owner"=>"save-a/player-a/journey-a",
   "edition"=>edition,"species"=>starter}
end

def gate(starter,edition,prior=nil,owner:"save-a/player-a/journey-a")
  AlolaFirstHauGate.new(owner:owner,edition:edition,starter_receipt:gift(starter,edition),prior:prior)
end

def offer(g, accept=true, actor=true)
  g.offer(position:AP,facing:6,accepted:accept,owned_actor:actor)
end

want={"ROWLET"=>[:POPPLIO,5,1,:TORRENT,nil,[:POUND,:WATERGUN,:GROWL]],
      "LITTEN"=>[:ROWLET,5,0,:OVERGROW,nil,[:TACKLE,:LEAFAGE,:GROWL]],
      "POPPLIO"=>[:LITTEN,5,0,:BLAZE,nil,[:SCRATCH,:EMBER,:GROWL]]}
for edition in AlolaStarterTransaction::EDITIONS
  for starter in want.keys
    [1,2].each do |decision|
      g=gate(starter,edition)
      pokemon, battle=Object.new,Object.new
      equal(want[starter],g.expected_party)
      equal(:declined,offer(g,false))
      equal(nil,g.result)
      equal(false,g.witness_heal([[pokemon,5,20]],[[pokemon,20,20]]))
      equal(:unavailable,offer(g,true,false))
      equal(:accepted,offer(g))
      equal(false,g.witness_heal([[pokemon,5,20]],[[Object.new,20,20]]))
      equal(true,g.witness_heal([[pokemon,5,20]],[[pokemon,20,20]]))
      equal(false,g.witness_start(battle,AlolaFirstHauGate::TYPE,[want[starter]],false))
      equal(false,g.witness_start(battle,AlolaFirstHauGate::TYPE,[[*want[starter][0..-2],[]]],true))
      equal(true,g.witness_start(battle,AlolaFirstHauGate::TYPE,[want[starter]],true))
      equal(false,g.witness_callback(Object.new,decision,AP))
      equal(false,g.witness_callback(battle,3,AP))
      equal(true,g.witness_callback(battle,decision,AP))
      equal(nil,g.witness_return(battle,decision,AP,blackout:true))
      equal(nil,g.witness_return(battle,3-decision,AP,blackout:false))
      receipt=g.witness_return(battle,decision,AP,blackout:false)
      equal({1=>"win",2=>"loss"}.fetch(decision),receipt.fetch("outcome"))
      equal(:already_completed,offer(g))
      reopened=gate(starter,edition,JSON.parse(JSON.generate(receipt)))
      equal(:already_completed,offer(reopened))
      equal(:unavailable,offer(gate(starter,edition,receipt.merge("owner"=>"other"))))
      equal(:unavailable,offer(gate(starter,edition,nil,owner:"other")))
    end
  end
end
g=gate("ROWLET","ULTRA_SUN")
equal(:accepted,offer(g))
equal(true,g.reset_unconfirmed)
equal(:accepted,offer(g))
equal(nil,g.result)
primary=AlolaFirstHauGate::PRIMARY_APPROACH
receipt=gift("ROWLET","ULTRA_SUN")
fresh=->(prior=nil) { AlolaFirstHauGate.new(owner:receipt["owner"],edition:receipt["edition"],
  starter_receipt:receipt,prior:prior,layout: :primary) }
g=fresh.call
equal(:unavailable,offer(g))
[2,1].each do |decision|
  equal(:accepted,g.offer(position:primary,facing:6,accepted:true,owned_actor:true))
  mon,battle=Object.new,Object.new
  equal(true,g.witness_heal([[mon,1,20]],[[mon,20,20]]))
  equal(true,g.witness_start(battle,AlolaFirstHauGate::TYPE,[want["ROWLET"]],true))
  equal(false,g.witness_callback(battle,decision,AP))
  equal(true,g.witness_callback(battle,decision,primary))
  actual=g.witness_return(battle,decision,primary,blackout:false)
  if decision==2
    equal(:retry,actual)
    equal(nil,g.result)
  else
    equal("win",actual["outcome"])
    equal(:already_completed,fresh.call(actual).offer(position:primary,facing:6,accepted:true,owned_actor:true))
    equal(:unavailable,fresh.call(actual.merge("outcome"=>"loss")).offer(position:primary,
      facing:6,accepted:true,owned_actor:true))
  end
end
puts "ALOLA_AL01H_FIRST_HAU_RULE_OK native=false installed=false"
