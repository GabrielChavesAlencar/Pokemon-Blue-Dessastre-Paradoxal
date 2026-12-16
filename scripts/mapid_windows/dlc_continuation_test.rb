# Run in the school trip fixture immediately after receiving the Roto-Stick.
study_west=PaldeaKitakamiSigns
field_site=->(mid,id,x,y) {
  ctx=fixture(mid,id,x,y)
  ctx[:hero]=ctx.delete(:player)
  ctx.merge(bag:$bag)
}
kieran=field_site.call(8063,3,16,18)
west_path=field_site.call(8063,7,2,12)
verify("orchard requires Kieran",!study_west.transfer?(:mossui_apple,**west_path))
cashier=Struct.new(:money).new(0)
verify("Kieran interruption",study_west.challenge(**kieran,player:cashier,battle:->(*) {0})==:unfinished &&
  !study_west.duel?($PokemonGlobal) && cashier.money==0)
fight_west=->(profile,team) {
  raise "Wrong pregame roster" unless profile==:before && team.map{|entry|entry.first(2)}==[[:SENTRET,12],[:YANMA,12]]
  1
}
verify("Kieran reward once",study_west.challenge(**kieran,player:cashier,battle:fight_west)==:won &&
  study_west.challenge(**kieran,player:cashier,battle:fight_west)==:already_done && cashier.money==528)
verify("Mossui to orchard and back",study_west.transfer?(:mossui_apple,**west_path) &&
  study_west.transfer?(:apple_mossui,**field_site.call(8065,1,44,14)))
verify("orchard to Loyalty Plaza and back",study_west.transfer?(:apple_plaza,**field_site.call(8065,2,22,11)) &&
  study_west.transfer?(:plaza_apple,**field_site.call(8075,1,14,11)))
plaza=field_site.call(8075,2,13,9)
verify("wrong plaque",study_west.photo(:hall_sign,**plaza,capture:yes,still_here:yes)==:wrong_owner)
verify("decline first plaque",study_west.photo(:loyalty_sign,**plaza,capture:no,still_here:yes)==:declined &&
  study_west.photos($PokemonGlobal).empty?)
verify("first plaque persistent",study_west.photo(:loyalty_sign,**plaza,capture:yes,still_here:yes)==:recorded &&
  study_west.photo(:loyalty_sign,**plaza,capture:yes,still_here:yes)==:already_done &&
  study_west.photos(Marshal.load(Marshal.dump($PokemonGlobal)))==[:loyalty_sign])
verify("field study cannot unlock Blueberry",!PaldeaExpansionGate.kitakami_ending?($PokemonGlobal) &&
  !PaldeaExpansionGate.blueberry_story?($PokemonGlobal))
