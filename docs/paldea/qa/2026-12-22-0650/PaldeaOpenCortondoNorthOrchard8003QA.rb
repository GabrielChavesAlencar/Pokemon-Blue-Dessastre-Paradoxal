# frozen_string_literal: true
# QA-only: ten full dry tiles at the north edge of the Cortondo southwest orchard.
# Must be loaded after the existing Cortondo walking map and after the R42 item/trainer sources.
module PaldeaOpenCortondoNorthOrchard8003QA
  MID=8003
  TARGETS=(11..20).map{|x| [x,31].freeze}.freeze
  APPROACHES=(11..20).map{|x| [x,30].freeze}.freeze
  PINNED={
    "Data/blue-paldea-opening/Map8003.rxdata"=>"260f5fd084a4bcbc79984ff45af2a466f9cfad198e9b2b4dc4622dc5e4806748",
    "Data/blue-paldea-integrated-qa/PaldeaOpenCortondoQA.rb"=>"8d7ea221422b04e077db1d86bd25bf2d0dcefda648023a5483470aa62dad4a24"
  }.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  def self.patch(id,raw,role,live=nil)
    return false unless @enabled && id==MID && owned? &&
      PaldeaIntegrated.approved?(id) && defined?(PaldeaOpenCortondoQA) &&
      PaldeaOpenCortondoQA.instance_variable_get(:@enabled)==true
    return false unless raw.is_a?(RPG::Map) && [raw.width,raw.height]==[110,50] &&
      raw.events.is_a?(Hash) && role && (role.passages[384]&15)==15 &&
      (role.passages[385]&15)==0 && role.priorities[384]==0 &&
      role.priorities[385]==0 && role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    forbidden={}
    raw.events.each_value{|e| forbidden[[e.x,e.y]]=true}
    live.events.each_value{|e| forbidden[[e.x,e.y]]=true} if live
    return false if (TARGETS+APPROACHES).any?{|pt| forbidden.key?(pt)}
    tt=raw.data
    return false unless APPROACHES.all?{|x,y| [tt[x,y,0],tt[x,y,1],tt[x,y,2]]==[385,0,0]}
    now=TARGETS.map{|x,y| [tt[x,y,0],tt[x,y,1],tt[x,y,2]]}
    return true if now.all?{|row| row==[385,0,0]}
    unless now.all?{|row| row==[384,0,0]}
      Paldea02.note("OPEN_GROUND_CORTONDO_NORTH_ORCHARD_REFUSED group_preimages")
      return false
    end
    written=[]
    begin
      TARGETS.each do |x,y|
        tt[x,y,0]=385
        written << [x,y]
      end
    rescue StandardError
      written.reverse_each{|x,y| tt[x,y,0]=384}
      raise
    end
    Paldea02.note("OPEN_GROUND_CORTONDO_NORTH_ORCHARD #{live ? 'CONTINUE' : 'FRESH'} map=8003 opened=10")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_CORTONDO_NORTH_ORCHARD_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaOpenCortondoNorthOrchard8003QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaOpenCortondoNorthOrchard8003QA::MID
          PaldeaOpenCortondoNorthOrchard8003QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end

  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINNED.each{|f,hash| PaldeaAndroidDisposableProfile.verify!(f,hash,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_open_cortondo_north_orchard_8003_qa,
      proc{|id,raw,role| PaldeaOpenCortondoNorthOrchard8003QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_CORTONDO_NORTH_ORCHARD_READY map=8003")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_CORTONDO_NORTH_ORCHARD_DISABLED",e)
    false
  end
end
PaldeaOpenCortondoNorthOrchard8003QA.bind!
