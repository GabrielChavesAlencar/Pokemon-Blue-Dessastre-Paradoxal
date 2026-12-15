require "json"
require "digest"
require_relative "../../scripts/regions/GalarPostgameStory"
spec=JSON.parse(File.binread(ARGV.fetch(0)))
def ck(ok);raise "Galar shared summit source contract rejected" unless ok;end
r=spec.fetch("site")
ck(spec["summit_count"]==1&&spec["map_id"].nil?&&spec["new_transfers"]==0&&
   !spec["native"]&&!spec["event_bound"]&&!spec["installer"]&&
   r.values_at("approach","actor","local_event")==[[22,20],[22,19],7672]&&
   spec.fetch("site_receipt")==Digest::SHA256.hexdigest(JSON.generate(r.sort.to_h)+"\n"))
m=BlueGalarPostgameStory
Player=Struct.new(:id);MapStub=Struct.new(:map_id)
# Mock ID 7090 exists ONLY in this detached test. Receipt has no live map ID.
[:sword,:shield].each do |edition|
  $game_map=MapStub.new(7022);$PokemonGlobal=Object.new;$player=Player.new(54)
  owner= -> {[$PokemonGlobal,$player,54,713].freeze}
  signer=Object.new
  approved=->(k,r,_,contract){r[:signed].equal?(signer)&&contract[:digest]==spec["site_receipt"]}
  p=->(**rest){{owner:54,starter:713,map_id:$game_map.map_id,signed:signer}.merge(rest)}
  combat=->(role){p.call(role:role,result:1,native_trainer_battle:true)}
  champ=false
  a={map_id:7090,digest:spec["site_receipt"],anchor:r["approach"]}
  owed={88=>m::TITLE.fetch(edition),99=>m::OPPOSITE.fetch(m::TITLE.fetch(edition))}
  story=m.bind(owner:owner,edition:edition,champion:->(v){champ&&v.equal?($PokemonGlobal)},
        summit:a,witness:approved,owns:->(v,mon,id){v.equal?($player)&&owed[id]==mon})
  ck(story&&!story.event(:weald_hop,combat.call(:weald_hop)))
  champ=true
  ck(story.event(:weald_hop,combat.call(:weald_hop))&&
     story.event(:weald_brother,combat.call(edition==:sword ? :sordward_weald : :shielbert_weald)))
  m::FIRST.each do |gym,mon|
    ck(story.event(:first_stadium,p.call(stadium:gym,species:mon,result:1,native_dynamax_outbreak:true)))
  end
  $game_map.map_id=7024
  ck(story.event(:lab_pair,combat.call(:wedgehurst_two_brothers).merge(hop_is_native_ally:true)))
  m::SECOND_SHARED.merge(m::SECOND_VARIANT.fetch(edition)).each do |gym,mon|
    ck(story.event(:second_stadium,p.call(stadium:gym,species:mon,result:1,native_dynamax_outbreak:true)))
  end
  ck(story.event(:ballonlea_bede,combat.call(:ballonlea_postgame_bede)))
  $game_map.map_id=7035
  ck(story.event(:plant_brother,combat.call(edition==:sword ? :shielbert_plant : :sordward_plant)))
  $game_map.map_id=7090
  site=p.call(anchor:a[:anchor],site_digest:a[:digest])
  calm=site.merge(species:owed[99],native_wild_win:true,stock_capture:false)
  ck(!story.event(:calm_opposite,calm.merge(anchor:[22,21]))&&
     !story.event(:calm_opposite,calm.merge(site_digest:"f"*64))&&
     !story.event(:calm_opposite,calm.merge(stock_capture:true))&&story.event(:calm_opposite,calm))
  title=site.merge(species:owed[88],personal_id:88,stock_capture:true,caught_here_after_normal_battle:true)
  alternate=title.merge(species:owed[99],personal_id:99)
  ck(!story.event(:primary_catch,title.merge(stock_capture:false))&&story.event(:primary_catch,title)&&
     !story.event(:complement_catch,alternate))
  $game_map.map_id=7022
  ck(story.event(:weald_hop_final,combat.call(:weald_hop_final)))
  $game_map.map_id=7090
  ck(!story.event(:summit_revisit,site.merge(native_return_after_leaving:false))&&
     story.event(:summit_revisit,site.merge(native_return_after_leaving:true))&&story.complement_available?)
  ck(!story.event(:complement_catch,alternate.merge(anchor:[22,21]))&&
     !story.event(:complement_catch,alternate.merge(personal_id:88))&&
     story.event(:complement_catch,alternate)&&!story.event(:complement_catch,alternate))
end
puts "MAPID_GALAR_G07_SHARED_SUMMIT_EDITION_MATRIX_OK editions=2 exact_site=true captures_per_edition=2 no_live_saves=true native=false"
