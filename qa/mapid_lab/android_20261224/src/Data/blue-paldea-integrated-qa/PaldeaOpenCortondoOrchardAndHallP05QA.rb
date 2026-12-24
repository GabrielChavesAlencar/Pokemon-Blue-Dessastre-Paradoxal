# frozen_string_literal: true
# QA-only: ten full dry tiles at the north edge of the Cortondo southwest orchard.
# Must be loaded after the existing Cortondo walking map and after the R42 item/trainer sources.
module PaldeaOpenCortondoNorthOrchard8003QA
  P05_HALL=[[[[93,12],[94,12],[94,13],[95,13]],[[92,12]],[[93,11],[93,13],[94,11],[94,14],[95,12],[95,14],[96,13]]],[[[88,13],[88,14],[89,12],[89,13],[90,12],[91,12]],[[92,12]],[[87,13],[87,14],[88,12],[88,15],[89,11],[89,14],[90,11],[90,13],[91,11],[91,13]]]].freeze
  P05_HALL.each{|group| group.each{|cells| cells.each(&:freeze).freeze}.freeze}
  P05_RUNTIME={2=>[90, 20, "Paldea: Cortondo reception exit [QA]"].freeze,3=>[92, 9, "Paldea: Cortondo registration [QA]"].freeze,8=>[94, 9, "Paldea: Cortondo battle escort [QA]"].freeze}.freeze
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
    patch_hall(raw,forbidden)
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

  def self.patch_hall(raw,occupied)
    return false unless P05_RUNTIME.all?{|i,shape| e=raw.events[i];e && [e.x,e.y,e.name]==shape}
    t=raw.data
    layers=proc{|x,y| [t[x,y,0],t[x,y,1],t[x,y,2]]}
    P05_HALL.each do |cells,anchor,rim|
      next if (cells+anchor).any?{|p|occupied.key?(p)} ||
        !anchor.all?{|x,y| layers.call(x,y)==[385,0,0]} ||
        !rim.all?{|x,y| layers.call(x,y)==[384,0,0]} ||
        !cells.all?{|x,y| layers.call(x,y)==[384,0,0]}
      wrote=[]
      begin
        cells.each do |x,y|
          t[x,y,0]=385
          wrote << [x,y]
        end
      rescue StandardError,ScriptError
        wrote.reverse_each{|x,y| t[x,y,0]=384}
        raise
      end
      Paldea02.note("PALDEA_ATLAS_CORTONDO_P05 map=8003 hall=#{wrote.length}")
    end
    true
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
