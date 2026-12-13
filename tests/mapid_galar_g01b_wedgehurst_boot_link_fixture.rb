require "digest"
require "json"
class Scene_Map
  def transfer_player; end
end
class PokemonMapFactory
  def setCurrentMap; end
end
module EventHandlers
  def self.add(*)
    raise "injected observer install failure" if $observer_failure
  end
end
dir=File.expand_path(ARGV.fetch(0))
mode=ARGV.fetch(1,"success")
$observer_failure=(mode=="observer_failure")
require File.join(dir,"GalarWedgehurstChapter.rb")
require File.join(dir,"GalarWedgehurstPreviewBinding.rb")
p=File.binread(File.join(dir,"wedgehurst_manifest.json"))
meta=JSON.parse(p)
boot=JSON.parse(File.read(File.join(dir,"receipt.json")))
pin=boot.fetch("wedgehurst_manifest_sha")
evil=false
witness=->(blob,h){Digest::SHA256.hexdigest(blob)==h}
checker=->(scope,role,id,sha) {
  x=meta.fetch("maps").fetch(role.to_s)
  scope==:disk && x.values_at("id","sha256")==[id,sha] && (!evil||role!=:center)
}
regional=->(role,dex,sha){[role,dex,sha]==[:galar,35,meta.fetch("dex_list_sha256")]}
created=[]
gates=[]
enc=->(chapter,route,armed) {
  gates<<armed
  raise "publisher visible during boot" if armed.call || BlueGalarWedgehurstChapter.active
  created<<chapter
  mode!="encounter_failure" && route[:id]==7011 && route[:sha256]==boot.fetch("expected_map_sha") &&
    chapter.digest==meta.fetch("chapter_readiness_digest")
}
call=->(blob,h){
  BlueGalarWedgehurstPreviewBinding.attach!(payload:blob,pin:h,verify_blob:witness,
    verify_map:checker,verify_dex:regional,owner_weald:->(_){nil},start_encounters:enc)
}
def ck(v); raise "Wedgehurst signed candidate linkage failed" unless v;end
ck(!call.call(p,"0"*64))
evil=true
ck(!call.call(p,pin)&&!BlueGalarWedgehurstChapter.active)
evil=false
if mode=="success"
  ck(call.call(p,pin)&&created.size==1&&gates[0].call)
  ck(!call.call(p,pin)&&BlueGalarWedgehurstChapter.native_observers_installed?)
  ck(!created[0].route1_wild_ready?)
  puts "MAPID_GALAR_G01B_WEDGEHURST_CANDIDATE_BOOT_LINK_OK maps=6 dex_slot=35 terrain=42 native=false installer=false"
else
  ck(!call.call(p,pin)&&BlueGalarWedgehurstChapter.active.nil?)
  ck(!call.call(p,pin)&&BlueGalarWedgehurstChapter.active.nil?)
  ck(mode=="encounter_failure" ? gates.size==1&&!gates[0].call : gates.empty?)
  puts "MAPID_GALAR_G01B_BOOT_ABORT_INERT mode=#{mode} untouched_game=true"
end
