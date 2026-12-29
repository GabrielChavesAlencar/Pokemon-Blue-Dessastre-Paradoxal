# frozen_string_literal: true
module MapIDPaldeaHealSunflora
  FLOWERS={3=>[1,4,28],4=>[2,13,30],5=>[3,16,27],6=>[4,13,31],7=>[5,17,34],
    8=>[6,16,32],9=>[7,26,36],10=>[8,24,41],11=>[9,28,40],12=>[10,29,45]}.freeze
  HEAL_CUE="Pkmn healing".freeze
  CENTERS=%i[PaldeaFiveTownCentersQA PaldeaThreeCentersQA PaldeaRemainingHubsCentersQA PaldeaGlaseadoCenterQA].freeze
  def self.paldea?(map)
    map && (8000...9000).cover?(map.map_id)
  end
  def self.heal_cue
    Object.new.__send__(:pbMEPlay,HEAL_CUE)
  end
  def self.play_once
    return if Thread.current[:mapid_paldea_heal_sound]
    Thread.current[:mapid_paldea_heal_sound]=true
    heal_cue
  end
  def self.with_service
    existing=Thread.current[:mapid_paldea_heal_service]
    return yield if existing
    Thread.current[:mapid_paldea_heal_service]=true
    begin
      result=yield
      play_once if result==:healed && paldea?($game_map)
      result
    ensure
      Thread.current[:mapid_paldea_heal_service]=nil
      Thread.current[:mapid_paldea_heal_sound]=nil
    end
  end
  module FieldJoy
    def serve(interpreter,eid,job)
      return super unless job==:joy && MapIDPaldeaHealSunflora.paldea?($game_map)
      MapIDPaldeaHealSunflora.with_service{super}
    end
  end
  module Nurse
    def heal(**kw)
      return super unless kw[:global].equal?($PokemonGlobal) && kw[:player].equal?($player) &&
        kw[:map].equal?($game_map) && MapIDPaldeaHealSunflora.paldea?($game_map)
      MapIDPaldeaHealSunflora.with_service{super}
    end
  end
  module Center
    def service(**kw)
      return super unless kw[:global].equal?($PokemonGlobal) && MapIDPaldeaHealSunflora.paldea?($game_map)
      MapIDPaldeaHealSunflora.with_service{super}
    end
  end
  def self.collected?(event,mapid,world)
    return false unless mapid==8004 && world && event
    row=FLOWERS[event.id]
    return false unless row && [event.x,event.y]==row[1..2] &&
      event.name==PaldeaArtazonSunflora::LABELS[row[0]]
    state=PaldeaArtazonSunflora.state(world)
    state && state[:found].include?(row[0])
  end
  def self.apply(map)
    return 0 unless map && map.map_id==8004 && [map.width,map.height]==[104,64] && $PokemonGlobal
    raw=map.instance_variable_get(:@map)
    return 0 unless raw.is_a?(RPG::Map)
    changed=0
    FLOWERS.each do |id, row|
      ev=map.events[id]
      next unless collected?(ev,map.map_id,$PokemonGlobal)
      # After collection, the blank self-switch page must not leave an invisible blocker.
      key=[8004,id,"A"]
      unless $game_self_switches[key]
        $game_self_switches[key]=true
        ev.refresh
      end
      ev.instance_variable_set(:@through,true)
      # The signed map uses tile 384 for collision and 385 for ground.
      # Only a collected flower's own exact tile may be released; never nearby terrain.
      x,y=row[1..2]
      next unless raw.data[x,y,0]==384 && raw.data[x,y,1]==0 && raw.data[x,y,2]==0
      next unless (map.passages[384]&15)==15 && (map.passages[385]&15)==0 &&
        map.terrain_tags[384]==0 && map.terrain_tags[385]==0 && map.priorities[384]==0 && map.priorities[385]==0
      next if map.events.any?{|other,e| other!=id && e.x==x && e.y==y}
      raw.data[x,y,0]=385
      changed+=1
    end
    changed
  end
  module FlowerRun
    def run(id,event,step)
      result=super
      MapIDPaldeaHealSunflora.apply($game_map) if [:found,:already_found,:complete,:already_complete].include?(result)
      result
    end
  end
  module Refresh
    def refresh(*args,&block)
      result=super
      if MapIDPaldeaHealSunflora.collected?(self,@map_id,$PokemonGlobal)
        @through=true
      end
      result
    end
  end
  module MapSetup
    def setup(*args,**kw,&block)
      result=super
      MapIDPaldeaHealSunflora.apply(self)
      result
    end
  end
  module Cache
    def load_map(*args,**kw,&block)
      result=super
      if $map_factory && $map_factory.respond_to?(:maps)
        $map_factory.maps.each{|m|MapIDPaldeaHealSunflora.apply(m)}
      end
      result
    end
  end
  def self.install!
    return true if @installed
    return false unless defined?(PaldeaArtazonSunflora) && defined?(MapIDFieldServices) &&
      defined?(PaldeaOpeningLosPlatos) && File.file?("Audio/ME/Pkmn healing.ogg")
    MapIDFieldServices.singleton_class.prepend(FieldJoy)
    PaldeaOpeningLosPlatos.singleton_class.prepend(Nurse)
    CENTERS.each do |name|
      next unless Object.const_defined?(name)
      c=Object.const_get(name)
      c.singleton_class.prepend(Center) if c.respond_to?(:service)
    end
    PaldeaArtazonSunflora.singleton_class.prepend(FlowerRun)
    Game_Event.prepend(Refresh)
    Game_Map.prepend(MapSetup)
    Game.singleton_class.prepend(Cache)
    @installed=true
  end
  module Boot
    def note(message)
      result=super
      if message.is_a?(String) && message.start_with?("PALDEA_FASTBOOT_FINISH")
        Paldea02.note(MapIDPaldeaHealSunflora.install! ? "MAPID_PALDEA_HEAL_SUNFLORA_READY" : "MAPID_PALDEA_HEAL_SUNFLORA_NOT_READY")
      end
      result
    end
  end
  def self.install_boot!
    return false unless defined?(Paldea02)
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
    true
  end
end

