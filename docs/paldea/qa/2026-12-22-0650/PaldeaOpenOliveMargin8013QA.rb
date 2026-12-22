# frozen_string_literal: true
# QA-only: two complete dry cells at the east edge of the South Two orchard.
# Must be loaded after the R27 walking map and after the R37 item/trainer sources.
module PaldeaOpenOliveMargin8013QA
  MID=8013
  TARGETS=[[33,26].freeze,[33,29].freeze].freeze
  APPROACHES=[[33,25].freeze,[34,26].freeze,[34,29].freeze,[33,30].freeze].freeze
  PINNED={
    "Data/blue-paldea-opening/Map8013.rxdata"=>"38cd8c5f0c66a03da707162e747d1bb219ef61a88ee15a413ea3328b52d512d0",
    "Data/blue-paldea-integrated-qa/PaldeaOpenSouthernGroundR27QA.rb"=>"b331e01ac35b6f639b7096abc27d41018f6e361fff23b3e42b230f7de8f6f4b7"
  }.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  def self.patch(id,raw,role,live=nil)
    return false unless @enabled && id==MID && owned? &&
      PaldeaIntegrated.approved?(id) && defined?(PaldeaOpenSouthernGroundQA) &&
      PaldeaOpenSouthernGroundQA.instance_variable_get(:@enabled)==true
    return false unless raw.is_a?(RPG::Map) && [raw.width,raw.height]==[69,52] &&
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
    return true if now==[[385,0,0],[385,0,0]]
    unless now==[[384,0,0],[384,0,0]]
      Paldea02.note("OPEN_GROUND_OLIVE_EDGE_REFUSED paired_preimages")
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
    Paldea02.note("OPEN_GROUND_OLIVE_EDGE #{live ? 'CONTINUE' : 'FRESH'} map=8013 opened=2")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_OLIVE_EDGE_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaOpenOliveMargin8013QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaOpenOliveMargin8013QA::MID
          PaldeaOpenOliveMargin8013QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_fine_olive_margin_8013_qa,
      proc{|id,raw,role| PaldeaOpenOliveMargin8013QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_OLIVE_EDGE_READY map=8013")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_OLIVE_EDGE_DISABLED",e)
    false
  end
end
PaldeaOpenOliveMargin8013QA.bind!
