# frozen_string_literal: true

require_relative "alola_iki_festival"

def yes(value,msg)
  raise msg unless value
end

m=AlolaIkiFestival
token=Object.new
bag={POKEBALL:5,m::STONE=>1}
lent={POKEBALL:5}
given={POKEBALL:5,m::RING=>1}
cases=0
m::EDITIONS.product(m::PARTNER.keys).each do |edition,starter|
  core={owner:"qa-fixture/#{edition}",edition:edition,starter:starter}
  wrong=m.new(**core,handoff:Object.new,authentic_handoff:token)
  yes(wrong.stage==:closed,"a foreign handoff opened the festival")
  gate=m.new(**core,handoff:token,authentic_handoff:token)
  battle=Object.new
  start={match:m::MATCH,actor: :HAU,battle:battle,observed_party:gate.roster}
  yes(gate.stage==:reported && !gate.start_battle(**start),"the stone was not borrowed yet")
  yes(gate.roster.map { |p| p.take(2) }==
    [[:PICHU,6],[{"ROWLET"=>:POPPLIO,"LITTEN"=>:ROWLET,"POPPLIO"=>:LITTEN}.fetch(starter),7]],
    "the festival roster is not distinct from the first rival")
  gift={actor: :HALA,before:lent,after:given}
  yes(!gate.lend_stone(handoff:token,actor: :KUKUI,before:bag,after:lent) &&
      !gate.lend_stone(handoff:token,actor: :HALA,before:bag,after:{POKEBALL:4}) &&
      !gate.grant_ring(**gift),"wrong actor or inventory was accepted")
  loan={handoff:token,actor: :HALA,before:bag,after:lent}
  yes(gate.lend_stone(**loan) && !gate.lend_stone(**loan),"the loan did not apply once")
  yes(!gate.start_battle(**start.merge(match:"alola:usum:route_01:first_hau")) &&
      !gate.start_battle(**start.merge(observed_party:[gate.roster.last])) &&
      gate.start_battle(**start),"a wrong rival match or roster counted")
  yes(!gate.observe_finish(battle:Object.new,decision:1,callback:1) &&
      !gate.observe_finish(battle:battle,decision:1,callback:2) &&
      !gate.grant_ring(**gift),"a copied result or incomplete battle counted")
  yes(gate.observe_finish(battle:battle,decision:1,callback:1) &&
      !gate.grant_ring(**gift.merge(after:{POKEBALL:4,m::RING=>1})) &&
      gate.grant_ring(**gift) && !gate.grant_ring(**gift) && gate.stage==:complete,
      "the trade did not preserve the rest of the inventory or repeat guard")
  losing=m.new(**core,handoff:token,authentic_handoff:token)
  yes(losing.lend_stone(**loan) && losing.start_battle(**start) &&
    losing.observe_finish(battle:battle,decision:2,callback:2) && losing.stage==:loss_observed &&
    !losing.grant_ring(**gift),"a loss was treated as the verified victory path")
  cases+=1
end
puts "ALOLA_AL01BX_IKI_FESTIVAL_SOURCE_OK cases=#{cases} installed=false"
