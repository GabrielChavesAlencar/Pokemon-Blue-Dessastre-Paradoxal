# frozen_string_literal: true
# Disposable Paldea QA only. Three flat pavement cells behind Medali Gym.
# The corridor is a dead end with one public access (31,35). No event/item changes.
module PaldeaOpenMedaliRearPavement8009QA
  HALL_CELLS=[[76,13],[76,14],[77,12],[77,13],[78,12],[80,12],[81,12],[82,12],[82,13],[83,13]].map(&:freeze).freeze
  HALL_ANCHOR=[[79,12]].map(&:freeze).freeze
  HALL_RIM=[[75,13],[75,14],[76,12],[76,15],[77,11],[77,14],[78,11],[78,13],[80,11],[80,13],[81,11],[81,13],[82,11],[82,14],[83,12],[83,14],[84,13]].map(&:freeze).freeze
  MID=8009
  TARGETS=[[28,35],[29,35],[30,35]].map(&:freeze).freeze
  ANCHOR=[31,35].freeze
  WALLS=[[27,35],[28,34],[29,34],[30,34],[28,36],[29,36],[30,36]].map(&:freeze).freeze
  ACTORS={
    1=>[29,40,"Paldea: Medali gym door [QA]"],
    2=>[43,32,"Paldea: Treasure Eatery entrance [QA]"],
    7=>[34,33,"Paldea: Santiago the student [QA]"],
    8=>[31,34,"Paldea: Gisela the student [QA]"],
    9=>[40,33,"Paldea: Adara the student [QA]"],
    10=>[37,30,"Paldea: Squawkabilly clue [QA]"],
    11=>[37,31,"Paldea: Stairs clue [QA]"],
    12=>[42,35,"Paldea: Ice cream stand clue [QA]"],
    16=>[186,14,"Paldea: Larry in the Treasure Eatery court [QA]"],
    17=>[25,57,"Paldea: Medali south road [QA]"],
  }.freeze
  ACTORS.each_value(&:freeze)
  PINNED={
    "Graphics/Pictures/PaldeaApproved8009/016.png"=>"762626558a4ec92fe068814948d44c27f3f560c31aeb45dc8b187fa089334466",
    "Graphics/Pictures/PaldeaApproved8009/017.png"=>"9f23eeb1569a7c944068a5397938ab4fe925f94b87d146c776d6f5bba17c1ccd",

    "Data/blue-paldea-campaign-android/Map8009.rxdata"=>"bd847a29f8c1b398d4b6b5ca1caa0778ca464e92ffd5d0f43962301203ecb521",
    "Data/blue-paldea-campaign-android/Role8009.rxdata"=>"5a2f2c584c50938026eb415ea09a3b9ad2e10c2e19a0c5f887dd3649788510e5",
    "Data/blue-paldea-integrated-qa/PaldeaOpenMedali8009QA.rb"=>"4995acfe467b471fc1afbf3857ef1f07c84c5340805e880da2e27534609fc6f1",
  }.freeze

  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  def self.base_ready?
    defined?(PaldeaOpenMedali8009QA) &&
      PaldeaOpenMedali8009QA.instance_variable_get(:@enabled)==true
  end

  def self.layers(table,point)
    x,y=point
    [table[x,y,0],table[x,y,1],table[x,y,2]]
  end

  def self.refused(reason)
    Paldea02.note("OPEN_GROUND_MEDALI_REAR_PAVEMENT_REFUSED map=8009 reason=#{reason}")
    false
  end

  def self.patch(id,raw,role,live=nil)
    return false unless id==MID && @enabled && owned?
    return refused("base") unless base_ready? && PaldeaIntegrated.approved?(id)
    return refused("geometry_or_role") unless raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==[196,58] && raw.events.is_a?(Hash) &&
      role && (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.priorities[384]==0 && role.priorities[385]==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return refused("story_actor_identity") unless ACTORS.all?{|eid,shape|
      e=raw.events[eid]
      e && [e.x,e.y,e.name]==shape
    }
    table=raw.data
    atlas_p11_hall(raw,table,live)
    return refused("anchor_or_boundary") unless layers(table,ANCHOR)==[385,0,0] &&
      WALLS.all?{|pt| layers(table,pt)==[384,0,0]}
    states=TARGETS.map{|pt| layers(table,pt)}
    return true if states.all?{|state| state==[385,0,0]}
    return refused("group_preimages") unless states.all?{|state| state==[384,0,0]}
    occupied=raw.events.values
    occupied=occupied+live.events.values if live
    return refused("occupied") if occupied.any?{|e| (TARGETS+[ANCHOR]).include?([e.x,e.y])}
    written=[]
    begin
      TARGETS.each do |x,y|
        table[x,y,0]=385
        written << [x,y]
      end
    rescue StandardError
      written.reverse_each{|x,y| table[x,y,0]=384}
      raise
    end
    Paldea02.note("OPEN_GROUND_MEDALI_REAR_PAVEMENT #{live ? 'CONTINUE' : 'FRESH'} map=8009 opened=3")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_MEDALI_REAR_PAVEMENT_EXCEPTION",e)
    false
  end

  def self.atlas_p11_hall(raw,table,live)
    return false unless HALL_ANCHOR.all?{|p| layers(table,p)==[385,0,0]} &&
      HALL_RIM.all?{|p| layers(table,p)==[384,0,0]}
    actors=raw.events.values
    actors=actors+live.events.values if live
    return false if actors.any?{|e| (HALL_CELLS+HALL_ANCHOR).include?([e.x,e.y])}
    states=HALL_CELLS.map{|p| layers(table,p)}
    return true if states.all?{|r| r==[385,0,0]}
    return false unless states.all?{|r| r==[384,0,0]}
    changed=[]
    begin
      HALL_CELLS.each do |x,y|
        table[x,y,0]=385
        changed << [x,y]
      end
    rescue StandardError,ScriptError
      changed.reverse_each{|x,y| table[x,y,0]=384}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_MEDALI_P11 map=8009 hall=#{changed.length}")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_MEDALI_P11_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaOpenMedaliRearPavement8009QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaOpenMedaliRearPavement8009QA::MID
          PaldeaOpenMedaliRearPavement8009QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_medali_rear_pavement_8009_qa,
      proc{|id,raw,role| PaldeaOpenMedaliRearPavement8009QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    @enabled=true
    Paldea02.note("OPEN_GROUND_MEDALI_REAR_PAVEMENT_READY map=8009")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_MEDALI_REAR_PAVEMENT_DISABLED",e)
    false
  end
end
PaldeaOpenMedaliRearPavement8009QA.bind!
