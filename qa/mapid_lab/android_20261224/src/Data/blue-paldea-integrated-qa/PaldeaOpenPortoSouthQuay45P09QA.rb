# frozen_string_literal: true
# Disposable Paldea QA only. Dry public sidewalk and timber dock of Porto Marinada.
# One existing connection (43,44); no item/event changes, no water or palm cells.
module PaldeaOpenPortoSouthQuay8007QA
  MID=8007
  SPANS=[[45,40,43],[46,37,40],[47,37,37],[48,37,37],[49,24,37],
         [50,18,24],[51,18,18],[52,18,18]].map(&:freeze).freeze
  ORIGINAL=SPANS.flat_map{|y,a,b| (a..b).map{|x| [x,y].freeze}}.freeze
  EXTENSION=[51,52].flat_map{|y| (19..24).map{|x| [x,y].freeze}}.freeze
  TARGETS=(ORIGINAL+EXTENSION).freeze
  ANCHOR=[43,44].freeze
  PALM_EDGE=[41,46].freeze
  WALLS=(TARGETS.flat_map{|x,y| [[x-1,y],[x+1,y],[x,y-1],[x,y+1]]}.uniq -
    TARGETS - [ANCHOR]).map(&:freeze).freeze
  raise "Porto quay footprint" unless ORIGINAL.length==33 && EXTENSION.length==12 && TARGETS.uniq.length==45 && WALLS.length==61 && WALLS.include?(PALM_EDGE)
  ACTORS={
    1=>[29,41,"Paldea: Kofu's market apprentice [QA]"],
    2=>[31,41,"Paldea: give Kofu his wallet [QA]"],
    3=>[33,41,"Paldea: Hoenn wakame auction [QA]"],
    4=>[53,16,"Paldea: Porto Marinada road to Asado [QA]"],
  }.freeze
  ACTORS.each_value(&:freeze)
  PINNED={
    "Data/blue-paldea-opening/Map8007.rxdata"=>"3484d0db2956a9a5bb94d9ff04ce0982e7126f6df0815cad0c545dda34131a4f",
    "Data/blue-paldea-opening/DonorTilesets.rxdata"=>"1f0bc9ba60c716ebcfe183f43a86b3bc2ac6d8c4aad25046ac5a2265f650fdc5",
    "Data/blue-paldea-integrated-qa/PaldeaOpenPortoSul8007QA.rb"=>"0247ed3bd35ef9ff4d5df8f9a3a2252381f89b1e71cf746bd728839a88fe773e",
  }.freeze

  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  def self.base_ready?
    defined?(PaldeaOpenPortoSul8007QA) &&
      PaldeaOpenPortoSul8007QA.instance_variable_get(:@enabled)==true
  end

  def self.layers(table,point)
    x,y=point
    [table[x,y,0],table[x,y,1],table[x,y,2]]
  end

  def self.refused(reason)
    Paldea02.note("OPEN_GROUND_PORTO_SOUTH_QUAY_REFUSED map=8007 reason=#{reason}")
    false
  end

  def self.patch(id,raw,role,live=nil)
    return false unless id==MID && @enabled && owned?
    return refused("base") unless base_ready? && PaldeaIntegrated.approved?(id)
    return refused("geometry_or_role") unless raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==[54,65] && raw.events.is_a?(Hash) &&
      role && (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.priorities[384]==0 && role.priorities[385]==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return refused("story_actor_identity") unless ACTORS.all?{|eid,shape|
      e=raw.events[eid]
      e && [e.x,e.y,e.name]==shape
    }
    table=raw.data
    return refused("anchor_or_boundary") unless layers(table,ANCHOR)==[385,0,0] &&
      WALLS.all?{|pt| layers(table,pt)==[384,0,0]}
    original=ORIGINAL.map{|pt| layers(table,pt)}
    extension=EXTENSION.map{|pt| layers(table,pt)}
    original_open=original.all?{|state| state==[385,0,0]}
    extension_open=extension.all?{|state| state==[385,0,0]}
    return true if original_open && extension_open
    return refused("group_preimages") unless extension.all?{|state| state==[384,0,0]} &&
      (original_open || original.all?{|state| state==[384,0,0]})
    change=original_open ? EXTENSION : TARGETS
    occupied=raw.events.values
    occupied=occupied+live.events.values if live
    return refused("occupied") if occupied.any?{|e| (TARGETS+[ANCHOR]).include?([e.x,e.y])}
    written=[]
    begin
      change.each do |x,y|
        table[x,y,0]=385
        written << [x,y]
      end
    rescue StandardError
      written.reverse_each{|x,y| table[x,y,0]=384}
      raise
    end
    Paldea02.note("OPEN_GROUND_PORTO_SOUTH_QUAY #{live ? 'CONTINUE' : 'FRESH'} map=8007 opened=#{written.length}")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_PORTO_SOUTH_QUAY_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaOpenPortoSouthQuay8007QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaOpenPortoSouthQuay8007QA::MID
          PaldeaOpenPortoSouthQuay8007QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end

  def self.bind!
    return true if @enabled
    return false unless owned? && base_ready?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINNED.each{|name,hash| PaldeaAndroidDisposableProfile.verify!(name,hash,crypto,4_000_000)}
    EventHandlers.add(:on_game_map_setup,:paldea_open_porto_south_quay_8007_qa,
      proc{|id,raw,role| PaldeaOpenPortoSouthQuay8007QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    @enabled=true
    Paldea02.note("OPEN_GROUND_PORTO_SOUTH_QUAY_READY map=8007 cells=45")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_PORTO_SOUTH_QUAY_DISABLED",e)
    false
  end
end
PaldeaOpenPortoSouthQuay8007QA.bind!
