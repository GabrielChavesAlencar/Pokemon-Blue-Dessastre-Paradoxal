# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasZeroGateApronP42RealQA
  MAP=8050
  SIZE=[100,37].freeze
  GROUPS=[[[[17,28],[17,29],[17,30],[17,31],[17,32],[18,28],[18,29],[18,30],[18,31],[18,32],[18,33],[19,28],[19,29],[19,30],[19,31],[19,32],[19,33],[20,28],[20,29],[20,30],[20,31],[20,32],[20,33],[21,28],[21,29],[21,30],[21,31],[21,32],[21,33],[22,32],[22,33]],[[23,32],[23,33]],[[16,28],[16,29],[16,30],[16,31],[16,32],[17,27],[17,33],[18,27],[18,34],[19,27],[19,34],[20,27],[20,34],[21,27],[21,34],[22,28],[22,29],[22,30],[22,31],[22,34]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={1=>[32,33,"Paldea: Area Zero entry [QA]"].freeze,2=>[86,23,"Paldea: Area Zero gate_exit [QA]"].freeze,3=>[86,22,"Paldea: Area Zero descent [QA]"].freeze,4=>[23,24,"Paldea: Zero Gate to West Three [QA]"].freeze}.freeze
  ARRIVALS=[[23,23],[76,19]].map(&:freeze).freeze
  PINS={"Data/blue-paldea-campaign-android/Map8050.rxdata"=>"525b99113ebbf6163478c8a88872953d3d0a0863739f3de5122a8753711bf7e5","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-campaign-android/Role8050.rxdata"=>"96815db3e79ddaef1a0b72653d05ff90a56ed7bf406dca063ca1a80dbae4e212","Graphics/Pictures/PaldeaApproved8050/008.png"=>"d06ce8b7beafeaff3f701700f0116e847f0ef2db4f64943a4655546fb2a66a29","Graphics/Pictures/PaldeaApproved8050/015.png"=>"3be5c9257a15ce69f83a37048f2e08f221afcf6b9a7bebf78fc1f82451d4dc87"}.freeze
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
    return false unless PaldeaIntegrated.zoom(MAP)==1 && ARRIVALS.all?{|x,y| tile.call(x,y)==OPEN}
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
    Paldea02.note("PALDEA_ATLAS_P42_REAL map=8050 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P42_REAL_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasZeroGateApronP42RealQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasZeroGateApronP42RealQA::MAP
          PaldeaAtlasZeroGateApronP42RealQA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p42_8050_real_qa,
      proc{|id,raw,role| PaldeaAtlasZeroGateApronP42RealQA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P42_REAL_READY map=8050")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P42_REAL_DISABLED",e)
    false
  end
end
PaldeaAtlasZeroGateApronP42RealQA.bind!
