# frozen_string_literal: true
# QA-only: three full grass tiles outside the native Sul One town road.
# Must be loaded after the existing Sul One walking map and current trainers/items.
module PaldeaOpenSulOnePublicMargins8012QA
  MID=8012
  TARGETS=[[29,21].freeze,[29,22].freeze,[38,25].freeze].freeze
  APPROACHES=[[28,21].freeze,[28,22].freeze,[38,24].freeze].freeze
  PINNED={
    "Data/blue-paldea-opening/Map8012.rxdata"=>"364b49bb68a227edd382f64ec1904127822e56e3d5d0945d444da9435f5d6673",
    "Data/blue-paldea-integrated-qa/PaldeaOpenPortoSul8012QA.rb"=>"d2c39a5fb85b09f030c2b0cdb444875b9d41a1b83ef597ce6d2aeb442b2da729"
  }.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  def self.patch(id,raw,role,live=nil)
    return false unless @enabled && id==MID && owned? &&
      PaldeaIntegrated.approved?(id) && defined?(PaldeaOpenPortoSul8012QA) &&
      PaldeaOpenPortoSul8012QA.instance_variable_get(:@enabled)==true
    return false unless raw.is_a?(RPG::Map) && [raw.width,raw.height]==[81,52] &&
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
      Paldea02.note("OPEN_GROUND_SUL1_PUBLIC_MARGINS_REFUSED group_preimages")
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
    Paldea02.note("OPEN_GROUND_SUL1_PUBLIC_MARGINS #{live ? 'CONTINUE' : 'FRESH'} map=8012 opened=3")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_SUL1_PUBLIC_MARGINS_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaOpenSulOnePublicMargins8012QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaOpenSulOnePublicMargins8012QA::MID
          PaldeaOpenSulOnePublicMargins8012QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_sul1_public_margins_8012_qa,
      proc{|id,raw,role| PaldeaOpenSulOnePublicMargins8012QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_SUL1_PUBLIC_MARGINS_READY map=8012")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_SUL1_PUBLIC_MARGINS_DISABLED",e)
    false
  end
end
PaldeaOpenSulOnePublicMargins8012QA.bind!
