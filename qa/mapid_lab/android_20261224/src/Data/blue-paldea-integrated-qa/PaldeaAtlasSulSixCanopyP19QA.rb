# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasSulSixCanopyP19QA
  MAP=8017
  SIZE=[62,60].freeze
  GROUPS=[[[[17,43]],[[16,43],[17,42]],[[17,44],[18,43]]],[[[37,39]],[[37,38],[38,39]],[[36,39],[37,40]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={127=>[35,4,"Paldea: 8017 > 8018"].freeze,128=>[10,40,"Paldea: 8017 > 8010"].freeze}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8017.rxdata"=>"ddff1bbe67e4cab3c163656774006aa319827705602614bc1a1ba585002befdf","Data/blue-paldea-campaign-android/Role8017.rxdata"=>"d4bd105f7cdcdb22dc03d42d3bd1eec51c6c2d9ba10c0fdda25bc558a17ceea0","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-integrated-qa/PaldeaFreeWalkSulSix8017QA.rb"=>"1613708c2ba22420756d122f6759f5d70a19313e2f8b552d25d0eb154b61b0ca","Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR68PalomaQA.rb"=>"aca95ce223f2e6d320fcc8151f0838fadf2dc3a69673233a380b698b1554740b","Data/blue-paldea-integrated-qa/PaldeaGroundItemsR67ExtQA.rb"=>"b7aefbf1f8fcf9de85ed6db73ca149c5518a38ab44a1810709351f49a0252864","Graphics/Pictures/PaldeaApproved8017/009.png"=>"06c758ec7b0a2433c252a3302a896c1e1b69c47a30a39d19039e4969822c0f4a","Graphics/Pictures/PaldeaApproved8017/010.png"=>"c54d4e275cdec836978071827ead7805ab52fe4d28ed47b15f78c656fd64b868"}.freeze
  CLOSED=[384,0,0].freeze
  OPEN=[385,0,0].freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply!(id, raw, role, live=nil)
    return false unless @enabled && id==MAP && owned? &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(id) &&
      raw.is_a?(RPG::Map) && [raw.width,raw.height]==SIZE
    return false unless role && (role.passages[384]&15)==15 &&
      (role.passages[385]&15)==0 && role.priorities[384]==0 &&
      role.priorities[385]==0 && role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false unless EVENTS.all?{|i,sig| e=raw.events[i]; e && [e.x,e.y,e.name]==sig}
    occupied=raw.events.values
    occupied=occupied+live.events.values if live
    data=raw.data
    tile=proc{|x,y| [data[x,y,0],data[x,y,1],data[x,y,2]]}
    return false unless PaldeaIntegrated.zoom(MAP)==1 && defined?(PaldeaFreeWalkSulSix8017QA) && PaldeaFreeWalkSulSix8017QA.instance_variable_get(:@verified).is_a?(Hash) && PaldeaFreeWalkSulSix8017QA.instance_variable_get(:@verified)[MAP]==true
    planned=[]
    GROUPS.each do |cells,anchors,rim|
      next unless anchors.all?{|x,y| tile.call(x,y)==OPEN} &&
        rim.all?{|x,y| tile.call(x,y)==CLOSED}
      next if occupied.any?{|e| cells.any?{|x,y| (e.x-x).abs+(e.y-y).abs<=2}}
      now=cells.map{|x,y| tile.call(x,y)}
      next if now.all?{|v| v==OPEN}
      next unless now.all?{|v| v==CLOSED}
      planned.concat(cells)
    end
    written=[]
    begin
      planned.each do |x,y|
        data[x,y,0]=385
        written << [x,y]
      end
    rescue StandardError,ScriptError
      written.reverse_each{|x,y| data[x,y,0]=384}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_P19 map=8017 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P19_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasSulSixCanopyP19QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasSulSixCanopyP19QA::MAP
          PaldeaAtlasSulSixCanopyP19QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|f,h| PaldeaAndroidDisposableProfile.verify!(f,h,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p19_8017_qa,
      proc{|id,raw,role| PaldeaAtlasSulSixCanopyP19QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P19_READY map=8017")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P19_DISABLED",e)
    false
  end
end
PaldeaAtlasSulSixCanopyP19QA.bind!
